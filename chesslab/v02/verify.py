"""Independent all-state and variation audit using python-chess and Syzygy.
Usage: python verify.py /path/to/syzygy
Requires WDL files KPvK, KQvK, KRvK, KBvK, KNvK.
"""
import json, re, sys, collections, hashlib
from pathlib import Path
import chess, chess.syzygy, chess.pgn
ROOT=Path(__file__).resolve().parent
ALPHABET="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
def board_for(i,k):
    t=i%2;b=(i>>1)%64;w=(i>>7)%64;p=(i>>13)+(8 if k=="P" else 0)
    if len({w,b,p})!=3:return None
    board=chess.Board(None)
    board.set_piece_at(w,chess.Piece(chess.KING,chess.WHITE))
    board.set_piece_at(b,chess.Piece(chess.KING,chess.BLACK))
    board.set_piece_at(p,chess.Piece.from_symbol(k))
    board.turn=not bool(t)
    return board
def table(k):
    text=(ROOT/f"table-{k}.js").read_text()
    return text.split("'")[1]
def index(board,k):
    p=next(iter(board.pieces(chess.Piece.from_symbol(k).piece_type,chess.WHITE)))
    return (((p-(8 if k=="P" else 0))*64+board.king(chess.WHITE))*64+board.king(chess.BLACK))*2+int(not board.turn)
def exact(board,tb):
    if board.is_checkmate():return not board.turn
    if board.is_stalemate() or board.is_insufficient_material():return False
    val=tb.probe_wdl(board)
    return val>0 if board.turn else val<0
def main():
    tbdir=Path(sys.argv[1]);tables={k:table(k) for k in "PQR"};report={}
    with chess.syzygy.open_tablebase(str(tbdir),load_dtz=False) as tb:
        for k,values in tables.items():
            count=win=draw=0
            for i,c in enumerate(values):
                board=board_for(i,k)
                valid=board is not None and board.is_valid()
                assert valid==(c!="0"),(k,i,"validity mismatch",board.fen() if board else None)
                if not valid:continue
                count+=1;truth=exact(board,tb);ours=ALPHABET.index(c)>1
                assert truth==ours,(k,i,board.fen(),"WDL mismatch",truth,ours)
                win+=truth;draw+=not truth
            report[k]={"states":count,"wins":win,"draws":draw}
            print(k,report[k],flush=True)
        positions=json.loads((ROOT/"positions.json").read_text())
        assert len(positions)==218 and len({p["id"] for p in positions})==218
        assert collections.Counter(p["theme"] for p in positions[:200])==dict.fromkeys(["king","pawn","defence","tempo"],50)
        for p in positions:
            b=chess.Board(p["fen"]);assert b.is_valid()
            assert set(m.uci() for m in b.legal_moves)==set(m["uci"] for m in p["moves"])
            assert sum(m["win"]!=bool(p["t"]) for m in p["moves"])==1
            for m in p["moves"]:
                q=chess.Move.from_uci(m["uci"]);assert b.san(q)==m["san"],(p["id"],m,b.san(q))
                b.push(q);assert exact(b,tb)==m["win"];b.pop()
            for step in p["pv"]:
                q=chess.Move.from_uci(step["uci"]);assert q in b.legal_moves,(p["id"],step)
                assert b.san(q)==step["san"],(p["id"],step,b.san(q))
                expected=exact(b,tb);b.push(q);assert exact(b,tb)==expected,(p["id"],step,"outcome not preserved")
            assert b.is_checkmate() if p["terminal"]=="checkmate" else (b.is_stalemate() or b.is_insufficient_material() or b.is_repetition(3) or b.halfmove_clock>=100),(p["id"],p["terminal"],b.fen())
        with (ROOT/"training.pgn").open() as f:
            count=0
            while (game:=chess.pgn.read_game(f)) is not None:
                assert not game.errors,game.errors
                p=positions[count];board=chess.Board(p["fen"])
                if p["t"]:board=board.mirror()
                assert game.board().fen()==board.fen() and board.turn==chess.WHITE
                def uci(s):
                    m=chess.Move.from_uci(s)
                    return chess.Move(chess.square_mirror(m.from_square),chess.square_mirror(m.to_square),promotion=m.promotion).uci() if p["t"] else s
                assert [m.uci() for m in game.mainline_moves()]==[uci(m["uci"]) for m in p["pv"]],p["id"]
                assert {node.move.uci() for node in game.variations}=={uci(m["uci"]) for m in p["moves"]}
                for m in game.mainline_moves():
                    assert m in board.legal_moves
                    board.push(m)
                assert board.is_checkmate() if not p["t"] else (board.is_stalemate() or board.is_insufficient_material() or board.is_repetition(3) or board.halfmove_clock>=100)
                count+=1
            assert count==218
        for n in range(1,10):
            with (ROOT/f"training-{n}.pgn").open() as f:
                for p in positions[(n-1)*25:n*25]:
                    game=chess.pgn.read_game(f)
                    assert game and not game.errors and game.board().turn==chess.WHITE
                    board=chess.Board(p["fen"])
                    if p["t"]:board=board.mirror()
                    assert game.board().fen()==board.fen()
                    def actual(s):
                        m=chess.Move.from_uci(s)
                        return chess.Move(chess.square_mirror(m.from_square),chess.square_mirror(m.to_square),promotion=m.promotion).uci() if p["t"] else s
                    assert [m.uci() for m in game.mainline_moves()]==[actual(m["uci"]) for m in p["pv"]],p["id"]
                    assert {node.move.uci() for node in game.variations}=={actual(m["uci"]) for m in p["moves"]},p["id"]
                assert chess.pgn.read_game(f) is None
    report["positions"]=218
    report["table_sha256"]={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(tbdir.glob("*.rtbw"))}
    (ROOT/"independent-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("PASS: exhaustive Syzygy WDL/validity, all exercise alternatives, SAN, PVs and PGN import parser.",flush=True)
if __name__=="__main__":main()
