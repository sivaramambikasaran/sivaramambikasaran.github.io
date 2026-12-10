"""Critical pawn races: generate fresh original, exact tablebase-checked examples.
Two strata: both queen in the reference line; or wrong White move permits an
immediate, outcome-worsening Black queen promotion that the correct line avoids.
"""
import argparse, hashlib, json, random, collections
from pathlib import Path
import chess, chess.syzygy
from generate import board, analyze, value, terminal, fen
from challenge import rebuild
ROOT=Path(__file__).resolve().parent
def signature(b):
    pieces=tuple(b.piece_map().keys())
    # Canonicalize horizontal reflections to avoid duplicates.
    a=tuple(sorted((p.symbol(),s) for s,p in b.piece_map().items()))
    c=tuple(sorted((p.symbol(),s^7) for s,p in b.piece_map().items()))
    return min(a,c)
def threat(b,tb,v,moves):
    for m,s,z,*_ in moves:
        if z>=v:continue
        b.push(m)
        replies=analyze(b,tb)
        for q,san,score,*_ in replies:
            if q.promotion==chess.QUEEN and score==-z:
                b.pop();return dict(whiteMistake=m.uci(),blackQueen=q.uci(),mistakeOutcome=z)
        b.pop()
    return None
def validate_record(r,tb,strict_reference=True):
    b=chess.Board(r["fen"]);v=r["objective"]
    assert b.is_valid() and b.turn and value(b,tb)==v
    assert len(b.pieces(chess.PAWN,chess.WHITE))==len(b.pieces(chess.PAWN,chess.BLACK))==1
    wp=next(iter(b.pieces(chess.PAWN,chess.WHITE)));bp=next(iter(b.pieces(chess.PAWN,chess.BLACK)))
    assert chess.square_rank(wp)>=4 and chess.square_rank(bp)<=3
    assert abs(chess.square_file(wp)-chess.square_file(bp))>=2
    moves=analyze(b,tb)
    assert sum(m[2]==v for m in moves)==1 and any(m[2]<v for m in moves)
    evidence=r["raceEvidence"]
    if evidence["kind"]=="both-queen":
        if strict_reference:
            assert any(i%2==0 and m.endswith("q") for i,m in enumerate(r["pv"][:12]))
            assert any(i%2==1 and m.endswith("q") for i,m in enumerate(r["pv"][:12]))
    else:
        assert evidence["kind"]=="stop-promotion"
        bad=chess.Move.from_uci(evidence["whiteMistake"]);assert bad in b.legal_moves
        b.push(bad);reply=chess.Move.from_uci(evidence["blackQueen"])
        assert reply in b.legal_moves and reply.promotion==chess.QUEEN
        assert -value(b,tb)==evidence["mistakeOutcome"]<v
        b.push(reply);assert value(b,tb)==evidence["mistakeOutcome"]
        b.pop();b.pop()
        if strict_reference:assert not any(i%2==1 and m.endswith("q") for i,m in enumerate(r["pv"]))
    for i,(f,m,options) in enumerate(r["states"]):
        assert fen(b)==f
        actual={x.uci():(s,z) for x,s,z,*_ in analyze(b,tb)}
        assert actual=={x[0]:(x[1],x[2]) for x in options}
        assert m==r["pv"][i] and actual[m][1]==(v if b.turn else -v)
        b.push_uci(m)
    assert terminal(b)==r["end"]
    assert b.is_checkmate() if v else not b.is_checkmate()
def main():
    ap=argparse.ArgumentParser();ap.add_argument("tables");ap.add_argument("--verify",action="store_true");a=ap.parse_args()
    manifest=json.loads((ROOT/"manifest.json").read_text())
    with chess.syzygy.open_tablebase(a.tables) as tb:
        if a.verify:
            rows=json.loads((ROOT/"data/critical.json").read_text())
            assert len(rows)==40 and collections.Counter(r["raceEvidence"]["kind"] for r in rows)=={"both-queen":20,"stop-promotion":20}
            for r in rows:validate_record(r,tb,manifest.get("replyPolicy",0)<3)
            print("CRITICAL VERIFY PASS",len(rows),flush=True);return
        used={signature(chess.Board(r["fen"])) for f in manifest["files"] if f!="data/critical.json" for r in json.loads((ROOT/f).read_text())}
        rng=random.Random(20261210);out=[]
        for kind in ("both-queen","stop-promotion"):
            n=0
            for attempt in range(150000):
                if kind=="both-queen":
                    p=rng.randrange(32,56);q=rng.randrange(8,32)
                else:
                    p=rng.randrange(32,56);q=rng.randrange(8,16)
                if abs(chess.square_file(p)-chess.square_file(q))<2:continue
                w,k=rng.sample(range(64),2);b=board(w,k,p,q)
                if b is None or signature(b) in used:continue
                v=value(b,tb)
                if v<0:continue
                moves=analyze(b,tb)
                if len(moves)<2 or sum(x[2]==v for x in moves)!=1:continue
                ev=threat(b,tb,v,moves) if kind=="stop-promotion" else {}
                if ev is None:continue
                initial=fen(b)
                try:r=rebuild(dict(id="KPKP-"+hashlib.sha256(initial.encode()).hexdigest()[:12],fen=initial,theme="critical",objective=v,difficulty="advanced"),tb)
                except (ValueError,AssertionError):continue
                line=r["pv"]
                if len(line)<5 or len(line)>140:continue
                if kind=="both-queen":
                    if not all(any(i%2==t and m.endswith("q") for i,m in enumerate(line[:12])) for t in (0,1)):continue
                elif any(i%2==1 and m.endswith("q") for i,m in enumerate(line)):continue
                r["raceEvidence"]={"kind":kind,**ev}
                r["difficulty"]="foundation" if len(line)<=12 else "intermediate" if len(line)<=30 else "advanced"
                validate_record(r,tb)
                used.add(signature(b));out.append(r);n+=1
                print("CRITICAL_RECORD "+json.dumps(r,separators=(",",":")),flush=True)
                if n==20:break
            if n!=20:raise RuntimeError((kind,n))
        print("CRITICAL_SUMMARY",json.dumps(dict(count=len(out),objectives=dict(collections.Counter(r["objective"] for r in out)),plies=sum(len(r["pv"]) for r in out))),flush=True)
if __name__=="__main__":main()
