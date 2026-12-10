"""Export KPK's generated reference lines with actual White to move."""
import json
from pathlib import Path
import chess
import chess.pgn
ROOT=Path(__file__).resolve().parent
def actual_move(uci,mirror):
    m=chess.Move.from_uci(uci)
    return chess.Move(chess.square_mirror(m.from_square),chess.square_mirror(m.to_square),promotion=m.promotion) if mirror else m
def export(rows,path):
    with path.open("w",encoding="utf-8") as out:
        for row in rows:
            b=chess.Board(row["fen"]);mirror=bool(row["t"])
            if mirror:b=b.mirror()
            assert b.turn
            g=chess.pgn.Game();g.setup(b)
            g.headers["Event"]=f"{row['id']} | {row['theme']} | {row['difficulty']}"
            g.headers["Site"]="ChessLab original"
            g.headers["Result"]="1/2-1/2" if mirror else "1-0"
            g.comment="White to move and "+("draw." if mirror else "win.")+" Complete reference ending."+(f" Opponent policy {row['replyPolicy']}." if row.get("replyPolicy") else "")
            node=g
            for i,step in enumerate(row["pv"]):
                m=actual_move(step["uci"],mirror);assert m in b.legal_moves
                nxt=node.add_variation(m)
                if i==0:
                    for alt in row["moves"]:
                        a=actual_move(alt["uci"],mirror)
                        if a!=m:node.add_variation(a,comment=("Black wins" if mirror else "White wins") if alt["win"] else "Draw")
                b.push(m);node=nxt
            node.comment=row["terminal"]
            print(g,file=out,end="\n\n")
def main():
    rows=json.loads((ROOT/"positions.json").read_text())
    export(rows,ROOT/"training.pgn")
    for i in range(0,len(rows),25):
        export(rows[i:i+25],ROOT/f"training-{i//25+1}.pgn")
if __name__=="__main__":main()
