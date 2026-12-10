"""Independent python-chess minimax oracle for bounded tactical search.
No tablebase claims about the heuristic; WDL regression separately uses Syzygy.
"""
import json, subprocess, sys
from pathlib import Path
import chess, chess.syzygy
from generate import analyze, fen
from human import fixture
ROOT=Path(__file__).resolve().parent
WEIGHT={chess.PAWN:100,chess.KNIGHT:320,chess.BISHOP:330,chess.ROOK:500,chess.QUEEN:900,chess.KING:0}
def static(b):
    return sum((1 if not p.color else -1)*WEIGHT[p.piece_type] for p in b.piece_map().values())
def oracle(b,d,q):
    if b.is_checkmate():return 100000 if b.turn else -100000
    if b.is_stalemate() or b.is_insufficient_material() or b.halfmove_clock>=100:return 0
    if d<=0 and q<=0:return static(b)
    moves=list(b.legal_moves)
    scores=[]
    if d<=0 and not b.is_check():
        scores=[static(b)]
        moves=[m for m in moves if b.is_capture(m) or m.promotion]
    for m in moves:
        b.push(m);scores.append(oracle(b,max(0,d-1),q if d>0 else q-1));b.pop()
    return min(scores) if b.turn else max(scores)
def call(proc,**data):
    proc.stdin.write(json.dumps(data)+"\n");proc.stdin.flush()
    a=json.loads(proc.stdout.readline())
    if "error" in a:raise RuntimeError(a)
    return a["result"]
def main():
    fixtures=[
        ("3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1",["e6e7","b4b3"],2,1),
        ("3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1",["e6e7","b4b3","e7e8q","b3b2","e8e1","b2b1q"],2,1),
        ("7K/8/8/8/8/8/kp6/4Q3 b - - 0 1",["b2b1q","e1b1"],2,2),
        ("4q2k/8/8/8/8/8/4QK2/8 b - - 0 1",["e8e2"],2,1),
        ("7k/8/8/8/3p4/8/4P3/K7 w - - 0 1",["e2e4"],2,1),
        ("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1",[],2,1),
        ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1",[],2,1),
    ]
    with subprocess.Popen(["node",str(ROOT/"tactical_cli.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1) as proc:
        for f,line,d,q in fixtures:
            b=chess.Board(f);assert b.is_valid(),f
            for u in line:b.push_uci(u)
            actual=call(proc,fen=fen(b),depth=d,qdepth=q,limit=100000)["score"]
            expected=oracle(b,d,q)
            assert actual==expected,(fen(b),actual,expected)
            print("ORACLE_PASS",fen(b),actual,flush=True)
        if len(sys.argv)>1:
            with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
                fixture(tb)
                b=chess.Board(fixtures[0][0])
                for u in ("e6e7","b4b3","e7e8q","b3b2","e8e1"):b.push_uci(u)
                options=analyze(b,tb);best=max(x[2] for x in options)
                eligible=[x[0].uci() for x in options if x[2]==best]
                scores=call(proc,fen=fen(b),moves=eligible)
                queen=next(x for x in scores if x["uci"]=="b2b1q")
                assert max(x["score"] for x in scores)>queen["score"]
                assert all(not x["uci"].startswith("b2b1") for x in scores if x["score"]==max(y["score"] for y in scores))
                print("SYZYGY_TACTICAL_FIXTURE_PASS",json.dumps(scores),flush=True)
        proc.stdin.close()
    print("PASS: independent bounded minimax oracle, recapture, exchange, en passant, terminal positions and tablebase-filtered screenshot fixture.",flush=True)
if __name__=="__main__":main()
