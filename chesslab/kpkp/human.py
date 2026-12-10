"""Human-critical opposition: exact WDL, material survival, viable promotion counterplay.
DTZ remains the tie-break outside an active race. Never force diversity at the
expense of the theoretical outcome. The position from the user's screenshot
is a regression fixture, not a hardcoded engine move.
"""
import argparse, json
from fractions import Fraction
from pathlib import Path
import chess, chess.syzygy
from generate import analyze, fen, terminal, value
ROOT=Path(__file__).resolve().parent
FIXTURE="3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1"
def race_active(b):
    bp=b.pieces(chess.PAWN,chess.BLACK);wp=b.pieces(chess.PAWN,chess.WHITE)
    return bool(bp and chess.square_rank(next(iter(bp)))<=4 and
                (wp and chess.square_rank(next(iter(wp)))>=3 or
                 b.pieces(chess.QUEEN,chess.WHITE) or b.pieces(chess.ROOK,chess.WHITE)))
def retention(b,end):
    weights={chess.PAWN:1,chess.KNIGHT:3,chess.BISHOP:3,chess.ROOK:5,chess.QUEEN:9}
    def material():
        units=[p.piece_type for p in b.piece_map().values() if not p.color and p.piece_type!=chess.KING]
        return len(units),sum(weights[p] for p in units)
    scores=[material()]
    if not end:
        for reply in list(b.legal_moves):
            b.push(reply);scores.append(material());b.pop()
    return min(x[0] for x in scores),min(x[1] for x in scores)
def pressure(b,tb,choice):
    m,san,v,d,zero=choice
    race=race_active(b)
    pawnmove=b.piece_type_at(m.from_square)==chess.PAWN
    oldpawn=next(iter(b.pieces(chess.PAWN,chess.BLACK)),None);oldking=b.king(chess.BLACK)
    b.push(m);end=terminal(b)
    replies=[] if end else analyze(b,tb)
    best=max((x[2] for x in replies),default=0);good=[x for x in replies if x[2]==best]
    bp=next(iter(b.pieces(chess.PAWN,chess.BLACK)),None)
    survives=bp is not None and any(x[0].to_square!=bp and not (b.is_en_passant(x[0]) and bp==x[0].to_square-8) for x in replies)
    active=0
    if race and pawnmove and not end:
        if m.promotion==chess.QUEEN:active=3
        elif m.promotion:active=2
        elif survives:active=2 if chess.square_rank(bp)==1 else 1
    support=0
    if race and bp is not None and oldpawn is not None and not pawnmove:
        support=chess.square_distance(oldking,oldpawn)-chess.square_distance(b.king(chess.BLACK),bp)
    distance=1 if zero or end else 1+d;repeats=2 if b.is_repetition(2) else 1
    retained,material=retention(b,end)
    rank=(-v,-retained,-active,-material,-distance if v<0 else distance if v>0 else 0,
          int(bool(end)),Fraction(len(good),len(replies)) if replies else Fraction(1),
          len(good),repeats,-support,-int(b.is_check()),m.uci())
    meta=[distance,int(bool(end)),len(good),len(replies),repeats,int(b.is_check()),active,support,retained,material]
    b.pop();return rank,meta
def ranked(b,tb,choices):
    if b.turn:return [(x,None) for x in choices]
    xs=[(pressure(b,tb,x),x) for x in choices];xs.sort(key=lambda x:x[0][0])
    return [(x,meta) for (_,meta),x in xs]
def rebuild(r,tb):
    b=chess.Board(r["fen"]);v=r["objective"];states=[];pv=[]
    for i in range(500):
        end=terminal(b)
        if end:break
        choices=ranked(b,tb,analyze(b,tb))
        m,san,z,d,zero=choices[0][0]
        if z!=(v if b.turn else -v):raise ValueError((r["id"],fen(b),z))
        states.append([fen(b),m.uci(),[[a.uci(),s,z,meta] for (a,s,z,_,_),meta in choices]])
        pv.append(m.uci());b.push(m)
    else:raise ValueError(("line too long",r["id"]))
    assert b.is_checkmate() if v else not b.is_checkmate(),r["id"]
    return dict(r,pv=pv,states=states,end=end)
def evidence(r):
    b=chess.Board(r["fen"]);moved=set();promos=set();threats=[];decisions=[]
    for i,(f,u,opts) in enumerate(r["states"]):
        m=chess.Move.from_uci(u)
        if not b.turn:
            piece=b.piece_type_at(m.from_square)
            if piece in (chess.PAWN,chess.KING):moved.add(piece)
        elif sum(x[2]==r["objective"] for x in opts)==1:decisions.append(i)
        if m.promotion==chess.QUEEN:promos.add(b.turn)
        b.push(m)
        if b.turn and b.pieces(chess.PAWN,chess.BLACK):
            bp=next(iter(b.pieces(chess.PAWN,chess.BLACK)))
            # Geometric immediate promotion threat: a clear next square,
            # not a claim that Black can legally ignore a future White check.
            if chess.square_rank(bp)==1 and b.piece_at(bp-8) is None:threats.append(i+1)
    return dict(mixed=chess.PAWN in moved and chess.KING in moved,bothQueen=len(promos)==2,blackThreatPlies=threats,criticalWhitePlies=decisions)
def fixture(tb):
    b=chess.Board(FIXTURE)
    for u in ("e6e7","b4b3","e7e8q","b3b2"):
        opts=ranked(b,tb,analyze(b,tb));m=chess.Move.from_uci(u)
        assert m in b.legal_moves
        match=next(x for x,_ in opts if x[0]==m)
        assert match[2]==(1 if b.turn else -1),(fen(b),u,match[2])
        if not b.turn:assert opts[0][0][0]==m,(fen(b),u,opts[0])
        b.push(m)
    print("FIXTURE_PASS",fen(b),flush=True)
    b.push_uci("e8e1")
    opts=ranked(b,tb,analyze(b,tb))
    chosen,meta=opts[0]
    queen,qmeta=next((x,a) for x,a in opts if x[0].uci()=="b2b1q")
    assert chosen[2]==max(x[2] for x,_ in opts)
    assert chosen[0].promotion is None and meta[8]>qmeta[8],(fen(b),opts)
    print("MATERIAL_FIXTURE_PASS",json.dumps({"selected":chosen[0].uci(),"san":chosen[1],"wdl":chosen[2],"retained":meta[8],"promotionWdl":queen[2],"promotionRetained":qmeta[8],"candidates":[[x[0].uci(),x[2],a] for x,a in opts]}),flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("tables");a.add_argument("--emit",action="store_true");a.add_argument("--verify",action="store_true");a=a.parse_args()
    manifest=json.loads((ROOT/"manifest.json").read_text());rows=[r for f in manifest["files"] for r in json.loads((ROOT/f).read_text())]
    with chess.syzygy.open_tablebase(a.tables) as tb:
        fixture(tb);out=[];changed=0
        for r in rows:
            n=rebuild(r,tb);n["humanEvidence"]=evidence(n)
            if a.verify:
                assert n["pv"]==r["pv"] and n["states"]==r["states"] and n["humanEvidence"]==r["humanEvidence"],r["id"]
            changed+=n["pv"]!=r["pv"];out.append(n)
            if a.emit:print("HUMAN_RECORD "+json.dumps(n,separators=(",",":")),flush=True)
        print("HUMAN_SUMMARY",json.dumps(dict(positions=len(out),changed=changed,plies=sum(len(r["pv"]) for r in out),mixed=sum(r["humanEvidence"]["mixed"] for r in out),bothQueen=sum(r["humanEvidence"]["bothQueen"] for r in out),blackThreat=sum(bool(r["humanEvidence"]["blackThreatPlies"]) for r in out))),flush=True)
if __name__=="__main__":main()
