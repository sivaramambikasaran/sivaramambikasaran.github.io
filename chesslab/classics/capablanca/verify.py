"""Independent audit of original-diagram FENs and SAN lines; exact Syzygy WDL along every main-line ply."""
import json,sys,io
from pathlib import Path
import chess,chess.pgn,chess.syzygy
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/"chapter1.json").read_text())
# Separate transcription of the visually inspected original diagrams.
diagrams={1:{"h8":"k","a1":"R","h1":"K"},2:{"e5":"k","e1":"K","h1":"R"},3:{"h8":"k","c1":"B","e1":"K","f1":"B"},4:{"e5":"k","e1":"K","h1":"Q"}}
assert len(data["records"])==len(diagrams)==4
assert len(set(r["id"] for r in data["records"]))==4
total=0;variants=0;pgns=[]
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
    for r in data["records"]:
        b=chess.Board(r["fen"]);assert b.is_valid() and b.turn
        assert {chess.square_name(k):v.symbol() for k,v in b.piece_map().items()}==diagrams[r["example"]]
        assert tb.probe_wdl(b)==2,r["id"]
        game=chess.pgn.Game();game.setup(b);game.headers.update({"Event":"Chess Fundamentals (1921), example "+str(r["example"]),"Site":"ChessLab transcription","White":"Illustrative White","Black":"Illustrative Black","Result":"1-0"})
        node=game;states=[b.copy()]
        for san in r["line"]:
            m=b.parse_san(san);assert b.san(m)==san,(r["id"],san,b.san(m))
            node=node.add_variation(m);b.push(m);states.append(b.copy());total+=1
            assert tb.probe_wdl(b)==(2 if b.turn else -2),(r["id"],san,b.fen())
        assert b.is_checkmate() and not b.turn,r["id"]
        for a in r["alternatives"]:
            b=states[a["at"]].copy();p=game
            for _ in range(a["at"]):p=p.variations[0]
            for san in a["line"]:
                m=b.parse_san(san);assert b.san(m)==san,(r["id"],san,b.san(m));p=p.add_variation(m);b.push(m)
                assert tb.probe_wdl(b)==(2 if b.turn else -2),(r["id"],san,b.fen())
            variants+=1
        pgn=str(game);reparsed=chess.pgn.read_game(io.StringIO(pgn))
        assert not reparsed.errors and reparsed.end().board().is_checkmate()
        pgns.append(pgn)
        print("CAPABLANCA_EXAMPLE_PASS",r["id"],len(r["line"]),flush=True)
(ROOT/"historical-study.pgn").write_text("\n\n".join(pgns)+"\n")
print("CAPABLANCA_SOURCE_REPLAY_PASS",json.dumps({"diagrams":4,"mainline_plies":total,"alternative_lines":variants,"exact_WDL":"white win throughout"}),flush=True)
