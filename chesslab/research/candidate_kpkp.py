"""Research-only KPKP candidate discovery. No published files are written."""
import argparse, collections, hashlib, json, math, random, subprocess, sys
from pathlib import Path
import chess, chess.syzygy
ROOT=Path(__file__).resolve().parents[1]/"kpkp"
sys.path.insert(0,str(ROOT))
from generate import candidates, THEMES
from adjudication import Oracle, fen, key, terminal
from release_rebuild import ranked, rebuild
from critical import signature
def profile(r):
    seen=set();critical=longest=streak=pawn_critical=under=promotions=choices=0;scarcity=0.
    for f,_,moves in r["states"]:
        b=chess.Board(f)
        if not b.turn:continue
        k=key(b)
        if not b.pawns or k in seen:streak=0;continue
        seen.add(k)
        good=[x for x in moves if x[2]==r["objective"]]
        if not good:raise ValueError("No correct alternatives")
        promotions+=any(len(x[0])==5 for x in moves)
        under+=all(len(x[0])==5 and not x[0].endswith("q") for x in good)
        if len(moves)<2:streak=0;continue
        choices+=1;scarcity+=min(3,math.log2(len(moves)/len(good)))
        if len(good)==1:
            critical+=1;streak+=1;longest=max(longest,streak)
            pawn_critical+=b.piece_type_at(chess.Move.from_uci(good[0][0]).from_square)==chess.PAWN
        else:streak=0
    score=math.floor((2*critical+longest+.5*scarcity+pawn_critical+2*under)*10+.5)/10
    level="master" if critical>=7 and score>=34 else "expert" if critical>=4 and score>=22 else "advanced" if score>=13 else "intermediate" if score>=7 else "foundation"
    return dict(version=1,level=level,score=score,critical=critical,longest=longest,choices=choices,scarcity=math.floor(scarcity*100+.5)/100,pawnCritical=pawn_critical,underpromotion=under,promotionChoices=promotions)
def prefix(r,o,proc):
    b=chess.Board(r["fen"]);states=[]
    for i in range(160):
        if terminal(b) or not b.pawns:return dict(r,states=states)
        xs=ranked(b,o,proc)
        if not xs or xs[0][0][2]!=(r["objective"] if b.turn else -r["objective"]):return None
        m=xs[0][0][0]
        states.append([fen(b),m.uci(),[[a.uci(),s,v,meta] for (a,s,v,_,_),meta in xs]])
        b.push(m)
    return None
def screen(r,o,proc):
    required=7 if r["difficulty"]=="master" else 4
    horizon=16;budget=256;nodes=0
    def visit(b,seen,left,need):
        nonlocal nodes
        if need<=0:return True
        if terminal(b) or not b.pawns:return False
        nodes+=1
        if nodes>budget:raise OverflowError("budget")
        if not b.turn:
            xs=ranked(b,o,proc)
            if not xs or xs[0][0][2]!=-r["objective"]:return False
            b.push(xs[0][0][0])
            try:return visit(b,seen,left,need)
            finally:b.pop()
        if not left:return False
        opts=o.analyze(b);good=[x for x in opts if x[2]==r["objective"]]
        if not good or max(x[2] for x in opts)!=r["objective"]:return False
        k=key(b)
        if k not in seen and len(opts)>1 and len(good)==1:need-=1
        if need<=0:return True
        h=seen|{k}
        for m,*_ in good:
            b.push(m)
            try:ok=visit(b,h,left-1,need)
            finally:b.pop()
            if not ok:return False
        return True
    try:ok=visit(chess.Board(r["fen"]),set(),horizon,required);unresolved=False
    except OverflowError:ok=False;unresolved=True
    return dict(pass_=ok,unresolved=unresolved,nodes=nodes,required=required,horizon=horizon,budget=budget)
def family(r):
    return {signature(chess.Board(f)) for f,_,_ in r["states"][:12] if f.split()[1]=="w" and "P" in f.split()[0] and "p" in f.split()[0]}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("tables");ap.add_argument("output",type=Path);ap.add_argument("--roots-per-theme",type=int,default=60);a=ap.parse_args()
    if a.roots_per_theme<=0:raise ValueError("Invalid search budget")
    a.output.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/"manifest.json").read_text());assert manifest["replyPolicy"]==7
    old=[r for f in manifest["files"] for r in json.loads((ROOT/f).read_text())]
    used={signature(chess.Board(r["fen"])) for r in old}
    for r in old:
        for f,_,_ in r["states"]:
            if f.split()[1]=="w" and "P" in f.split()[0] and "p" in f.split()[0]:used.add(signature(chess.Board(f)))
    rng=random.Random(20261210);stats=collections.Counter();accepted=[]
    with chess.syzygy.open_tablebase(a.tables) as tb, subprocess.Popen(["node",str(ROOT/"tactical_cli.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1) as proc:
        for theme in THEMES:
            examined=0
            for attempt,b in enumerate(candidates(rng,theme)):
                if examined>=a.roots_per_theme or attempt>=15000:break
                sig=signature(b)
                if sig in used:continue
                o=Oracle(tb);goal=o.value(b)
                if goal not in (0,1):continue
                opts=o.analyze(b);good=[x for x in opts if x[2]==goal]
                if len(opts)<3 or len(good)!=1:continue
                if theme=="king" and b.piece_type_at(good[0][0].from_square)!=chess.KING:continue
                if theme=="tempo":
                    other=b.copy(stack=False);other.turn=chess.BLACK
                    if not other.is_valid() or -o.value(other)==goal:continue
                used.add(sig);examined+=1;stats["examined"]+=1
                f=fen(b);r=dict(id="KPKP-"+hashlib.sha256(f.encode()).hexdigest()[:12],fen=f,theme=theme,objective=goal)
                x=prefix(r,o,proc)
                if x is None:stats["referenceRejected"]+=1;continue
                p=profile(x)
                if p["level"] not in ("expert","master"):stats["profileRejected"]+=1;continue
                r["difficulty"]=p["level"];proof=screen(r,o,proc)
                if not proof["pass_"]:stats["budgetRejected" if proof["unresolved"] else "escapeRejected"]+=1;continue
                try:n=rebuild(r,o,proc)
                except ValueError:stats["referenceRejected"]+=1;continue
                if profile(n)!=p:raise ValueError("Pawn-prefix/full profile mismatch")
                stats["passed"]+=1;accepted.append(dict(record=n,profile=p,screen=proof,raw=o.raw))
            print("KPKP_SEARCH_THEME",theme,examined,dict(stats),flush=True)
    accepted.sort(key=lambda a:(-a["profile"]["score"],-a["profile"]["longest"],a["record"]["id"]))
    keep=[];raw={};families=set();counts=collections.Counter()
    for a0 in accepted:
        r=a0["record"];stratum=a0["profile"]["level"]+":"+("win" if r["objective"] else "draw");f=family(r)
        if counts[stratum]>=6 or f&families:continue
        counts[stratum]+=1;families.update(f)
        for k,v in a0.pop("raw").items():
            if k in raw:assert raw[k]==v,k
            raw[k]=v
        keep.append(a0)
    report=dict(course="kpkp",policy=7,metric=1,sourceRoots=len(old),rootsPerTheme=a.roots_per_theme,**stats,selected=dict(counts),shortlisted=len(keep),cachePositions=len(raw))
    (a.output/"candidates.json").write_text(json.dumps(keep,separators=(",",":"))+"\n")
    (a.output/"cache.json").write_text(json.dumps(raw,separators=(",",":"))+"\n")
    (a.output/"generation.json").write_text(json.dumps(report,indent=2)+"\n")
    print("KPKP_CANDIDATES",json.dumps(report),flush=True)
if __name__=="__main__":main()
