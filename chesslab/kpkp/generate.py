"""Generate original KPKP training positions with local Syzygy WDL/DTZ.
All positions are sampled independently; no chess books or puzzle collections.
"""
import argparse, collections, json, random, hashlib
from pathlib import Path
import chess, chess.syzygy, chess.pgn
ROOT=Path(__file__).resolve().parent
THEMES=("races","contact","blockade","king","tempo")
TARGET=40
def fen(b):return b.fen(en_passant="legal")
def terminal(b):
    if b.is_checkmate():return "checkmate"
    if b.is_stalemate():return "stalemate"
    if b.is_insufficient_material():return "insufficient material"
    if b.is_repetition(3):return "threefold repetition"
    if b.halfmove_clock>=100:return "fifty-move claim"
    return None
def value(b,tb):
    # Fresh positions are judged with the fifty-move rule; cursed wins / blessed losses are draws.
    if b.is_checkmate():return -1
    if b.is_stalemate() or b.is_insufficient_material():return 0
    w=tb.probe_wdl(b)
    if abs(w)!=2:return 0
    if b.halfmove_clock and abs(tb.probe_dtz(b))+b.halfmove_clock>100:
        return 0
    return 1 if w>0 else -1
def analyze(b,tb):
    a=[]
    for m in list(b.legal_moves):
        san=b.san(m);zero=b.is_zeroing(m)
        b.push(m)
        v=-value(b,tb)
        if b.is_repetition(3) or b.halfmove_clock>=100 and not b.is_checkmate():v=0
        d=abs(tb.probe_dtz(b)) if not terminal(b) else 0
        b.pop()
        a.append((m,san,v,d,zero))
    # On wins prefer progress to a zeroing move / mate. For draws, stable tie-break.
    a.sort(key=lambda x:(-x[2],0 if x[2]>0 and x[4] else 1,x[3] if x[2]>0 else -x[3] if x[2]<0 else 0,x[0].uci()))
    return a
def board(w,k,p,q):
    if len({w,k,p,q})!=4:return None
    b=chess.Board(None)
    for sq,pc in ((w,"K"),(k,"k"),(p,"P"),(q,"p")):b.set_piece_at(sq,chess.Piece.from_symbol(pc))
    b.turn=chess.WHITE
    return b if b.is_valid() and not b.is_game_over() else None
def candidates(rng,theme):
    ps=list(range(8,56))
    while True:
        p=rng.choice(ps);f=chess.square_file(p);r=chess.square_rank(p)
        if theme=="blockade":
            qs=[q for q in ps if chess.square_file(q)==f and chess.square_rank(q)>r]
        elif theme=="contact":
            qs=[q for q in ps if abs(chess.square_file(q)-f)==1 and abs(chess.square_rank(q)-r)<=2]
        elif theme=="races":
            qs=[q for q in ps if abs(chess.square_file(q)-f)>=2 and chess.square_rank(q)<=4 and r>=3]
        else:qs=ps
        if not qs:continue
        q=rng.choice(qs);w,k=rng.sample(range(64),2);b=board(w,k,p,q)
        if b is not None:yield b
def make_record(b,tb,theme,seq):
    v=value(b,tb)
    if v<0:return None
    moves=analyze(b,tb)
    good=[m for m in moves if m[2]==v]
    if len(moves)<2 or len(good)!=1:return None
    if theme=="king" and b.piece_type_at(good[0][0].from_square)!=chess.KING:return None
    if theme=="tempo":
        other=b.copy(stack=False);other.turn=chess.BLACK
        if not other.is_valid() or -value(other,tb)==v:return None
    initial=fen(b);root=initial.split()[0];line=[];states=[];g=chess.pgn.Game();g.setup(b);node=g
    for step in range(180):
        end=terminal(b)
        if end:break
        choices=analyze(b,tb)
        if not choices:return None
        m,san,val,_,_=choices[0]
        if val!=(v if b.turn else -v):return None
        # Local cache contains exact legal options along this demonstration, including all correct alternatives.
        states.append([fen(b),m.uci(),[[a.uci(),s,z] for a,s,z,_,_ in choices]])
        line.append(m.uci())
        if step==0:
            node=node.add_variation(m)
            for alt,s,z,_,_ in choices[1:]:
                g.add_variation(alt,comment=("White wins" if z==1 else "Draw" if z==0 else "White loses"))
        else:node=node.add_variation(m)
        b.push(m)
    else:return None
    if len(line)<5 or len(line)>140:return None
    if v==1 and not b.is_checkmate():return None
    if v==0 and b.is_checkmate():return None
    ident="KPKP-"+hashlib.sha256(initial.encode()).hexdigest()[:12]
    d="foundation" if len(line)<=12 else "intermediate" if len(line)<=30 else "advanced"
    g.headers["Event"]=ident+" | "+theme
    g.headers["Site"]="ChessLab original"
    g.headers["Result"]="1-0" if v else "1/2-1/2"
    g.comment="White to move and "+("win" if v else "draw")+". Play the full ending."
    node.comment=end
    return dict(id=ident,fen=initial,theme=theme,objective=v,difficulty=d,pv=line,end=end,states=states),str(g)+"\n\n"
def main():
    ap=argparse.ArgumentParser();ap.add_argument("tables");ap.add_argument("--emit",action="store_true");a=ap.parse_args()
    rng=random.Random(20261209);out=[];games=[];used=set()
    with chess.syzygy.open_tablebase(a.tables) as tb:
        for theme in THEMES:
            count=collections.Counter()
            for attempt,b in enumerate(candidates(rng,theme)):
                if attempt>200000:raise RuntimeError((theme,count))
                key=b.board_fen()
                if key in used:continue
                v=value(b,tb)
                # Balanced when available; prefer drawing examples, but don't cap at an infeasible quota.
                if v<0 or count[v]>=30 and attempt<50000:continue
                record=make_record(b.copy(),tb,theme,len(out))
                if record is None:continue
                rec,pgn=record
                used.add(key);out.append(rec);games.append(pgn);count[v]+=1
                if sum(count.values())==TARGET:break
            print("THEME",theme,dict(count),flush=True)
    assert len(out)==200 and all(chess.Board(x["fen"]).turn for x in out)
    (ROOT/"positions.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
    (ROOT/"training.pgn").write_text("".join(games))
    for i in range(8):(ROOT/f"training-{i+1}.pgn").write_text("".join(games[i*25:(i+1)*25]))
    if a.emit:
        for rec in out:
            # Emit one compact record per position for audited transfer into the site repository.
            print("CHESSLAB_RECORD "+json.dumps(rec,separators=(",",":")),flush=True)
    print("GENERATED",len(out),collections.Counter(x["difficulty"] for x in out),flush=True)
if __name__=="__main__":main()
