"""Regenerate one theme with latest shared tactical kernel and clock-aware raw cache."""
import argparse, collections, json, subprocess, sys
from fractions import Fraction
from pathlib import Path
import chess, chess.syzygy, chess.pgn
from adjudication import Oracle, terminal, fen, key
from human import retention, race_active, evidence
from test_tactical import call
from precision import evaluate as precision_evaluate
import hashlib
ROOT=Path(__file__).resolve().parent
def rank(x,meta):
    m,san,v,d,z=x
    dist,end,good,total,repeats,check,active,support,retained,material,tactics,defended=meta[:12]
    precision=meta[12] if len(meta)>12 else 0
    return (-v,-tactics,-defended,-retained,-active,-material,-dist if v<0 else dist if v>0 else 0,end,-precision,Fraction(good,total) if total else Fraction(1),good,repeats,-support,-check,m.uci())
def defended_retention(b,end):
    # Independent python-chess implementation of immediate recapture safety.
    weights={chess.PAWN:100,chess.KNIGHT:320,chess.BISHOP:330,chess.ROOK:500,chess.QUEEN:900,chess.KING:100000}
    count=sum(p.color==chess.BLACK and p.piece_type!=chess.KING for p in b.piece_map().values())
    if end:return count
    best=count
    for m in list(b.legal_moves):
        if not b.is_capture(m):continue
        victim=chess.PAWN if b.is_en_passant(m) else b.piece_type_at(m.to_square)
        b.push(m);capturer=b.piece_type_at(m.to_square)
        recaptured=any((r.to_square==m.to_square or b.is_en_passant(r) and r.to_square+8==m.to_square) and weights[capturer]>=weights[victim] for r in b.legal_moves)
        b.pop()
        if not recaptured:best=min(best,count-1)
    return best
def pressure(b,o,x):
    m,san,v,d,zero=x;race=race_active(b);pawn=b.piece_type_at(m.from_square)==chess.PAWN
    oldp=next(iter(b.pieces(chess.PAWN,chess.BLACK)),None);oldk=b.king(chess.BLACK)
    b.push(m);end=terminal(b);replies=[] if end else o.analyze(b);best=max((a[2] for a in replies),default=0);good=sum(a[2]==best for a in replies)
    bp=next(iter(b.pieces(chess.PAWN,chess.BLACK)),None)
    survives=bp is not None and any(a[0].to_square!=bp and not(b.is_en_passant(a[0]) and bp==a[0].to_square-8) for a in replies)
    active=0
    if race and pawn and not end:
        if m.promotion==chess.QUEEN:active=3
        elif m.promotion:active=2
        elif survives:active=2 if chess.square_rank(bp)==1 else 1
    support=chess.square_distance(oldk,oldp)-chess.square_distance(b.king(chess.BLACK),bp) if race and bp is not None and oldp is not None and not pawn else 0
    retained,material=retention(b,end)
    meta=[1 if zero or end else 1+d,int(bool(end)),good,len(replies),2 if b.is_repetition(2) else 1,int(b.is_check()),active,support,retained,material]
    defended=defended_retention(b,end)
    b.pop();return meta,defended
def ranked(b,o,proc,policy=7,benchmark=None):
    opts=o.analyze(b)
    if b.turn:return [(x,None) for x in opts]
    v=max(x[2] for x in opts);eligible=[x[0].uci() for x in opts if x[2]==v]
    scores={x["uci"]:x["score"] for x in call(proc,fen=fen(b),moves=eligible)} if len(eligible)>1 else {}
    out=[]
    for x in opts:
        meta,defended=pressure(b,o,x)
        out.append((x,meta+[scores.get(x[0].uci(),0),defended]))
    baseline=sorted(out,key=lambda a:rank(*a))
    if policy<7:return baseline
    tier=rank(*baseline[0])[:8]
    eligible=[x for x,meta in baseline if rank(x,meta)[:8]==tier]
    contested=len(eligible)>1 and bool(b.pawns)
    scores=precision_evaluate(b,o,eligible) if contested else {}
    for x,meta in out:meta.append(0 if scores is None else scores.get(x[0].uci(),0))
    result=sorted(out,key=lambda a:rank(*a))
    if benchmark is not None and contested:
        benchmark["contests"]+=1
        if scores is None:benchmark["budgetFallback"]+=1
        else:
            benchmark["scored"]+=1
            old=baseline[0][0][0].uci();new=result[0][0][0].uci()
            benchmark["baselinePressure"]+=scores[old]
            benchmark["policy7Pressure"]+=scores[new]
            benchmark["changedReplies"]+=int(old!=new)
            assert scores[new]>=scores[old]
    return result
def rebuild(r,o,proc,benchmark=None):
    b=chess.Board(r["fen"]);goal=r["objective"];states=[];pv=[]
    for i in range(500):
        end=terminal(b)
        if end:break
        choices=ranked(b,o,proc,benchmark=benchmark)
        if not choices:raise ValueError("no moves")
        m,san,v,d,z=choices[0][0]
        if v!=(goal if b.turn else -goal):raise ValueError(f"outcome mismatch {fen(b)}: {v} expected {goal if b.turn else -goal}")
        states.append([fen(b),m.uci(),[[a.uci(),s,x,meta] for (a,s,x,_,_),meta in choices]])
        # Warm all outcome-preserving White branches in the first 8 plies,
        # plus their Black replies. Store raw position facts, not path values.
        if b.turn and i<8:
            for alt,_ in choices:
                if alt[2]!=goal:continue
                b.push(alt[0])
                if not terminal(b):
                    for u,_,_,_ in o.row(b):
                        b.push_uci(u)
                        if not terminal(b):o.row(b)
                        b.pop()
                b.pop()
        pv.append(m.uci());b.push(m)
    else:raise ValueError("line did not terminate")
    if bool(b.is_checkmate())!=bool(goal):raise ValueError("incorrect terminal outcome")
    n=dict(r,pv=pv,states=states,end=end);n["humanEvidence"]=evidence(n)
    if n.get("raceEvidence",{}).get("kind")=="both-queen" and not n["humanEvidence"]["bothQueen"]:n.pop("raceEvidence")
    return n
def main():
    a=argparse.ArgumentParser();a.add_argument("tables");a.add_argument("theme");a.add_argument("--output",default="release-stage");args=a.parse_args()
    rows=json.loads((ROOT/f"data/{args.theme}.json").read_text());out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    success=[];failed=[];bench=collections.Counter();heldout=collections.Counter()
    with chess.syzygy.open_tablebase(args.tables) as tb, subprocess.Popen(["node",str(ROOT/"tactical_cli.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1) as proc:
        o=Oracle(tb)
        for r in rows:
            try:
                local=collections.Counter()
                n=rebuild(r,o,proc,local);success.append(n)
                bench.update(local)
                if int(hashlib.sha256(r["id"].encode()).hexdigest(),16)%5==0:heldout.update(local);heldout["roots"]+=1
                print("STAGED",r["id"],len(n["pv"]),n["end"],flush=True)
            except ValueError as exc:
                failed.append({"id":r["id"],"reason":str(exc)})
                print("UNRESOLVED",failed[-1],flush=True)
        # Exact user's Qe1 branch and the two preceding race moves are also cached.
        if args.theme=="races":
            b=chess.Board("3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1")
            for u in ("e6e7","b4b3","e7e8q","b3b2","e8e1","a3a2","e1a5","a2b1","d8d7","b1c2","a5a2","c2c1","a2c4","c1d2","c4b3"):
                o.row(b)
                for m in list(b.legal_moves):
                    b.push(m)
                    if not terminal(b):o.row(b)
                    b.pop()
                b.push_uci(u)
            o.row(b)
            for m in list(b.legal_moves):
                b.push(m);o.row(b);b.pop()
        proc.stdin.close()
        (out/f"{args.theme}.json").write_text(json.dumps(success,separators=(",",":"))+"\n")
        (out/f"cache-{args.theme}.json").write_text(json.dumps(o.raw,separators=(",",":"))+"\n")
        report={"theme":args.theme,"expected":len(rows),"passed":len(success),"cachePositions":len(o.raw),"unresolved":failed,"policy":7,"benchmark":dict(bench),"heldout":dict(heldout)}
        (out/f"report-{args.theme}.json").write_text(json.dumps(report,indent=2)+"\n")
        print("RELEASE_SUMMARY",json.dumps(report),flush=True)
    if failed:raise SystemExit(1)
if __name__=="__main__":main()
