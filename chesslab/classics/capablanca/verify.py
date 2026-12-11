"""Audit source-study moves with independent python-chess and exact WDL for elementary diagrams.
Historical lines need not preserve WDL in illustrative mistakes. No full middlegame
optimality claim. The 1921 source ledger is the human transcription evidence."""
import json,sys,io
from pathlib import Path
import chess,chess.pgn,chess.syzygy
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/"chapter1.json").read_text())
assert [r["example"] for r in data["records"]]==list(range(1,22))
assert len({r["id"] for r in data["records"]})==21
assert [s["number"] for s in data["sections"]]==list(range(1,9))
assert [s["recordCount"] for s in data["sections"]]==[4,2,4,6,0,1,2,2]
assert len(data["sections"][4]["concept"]["questions"])==3
total=0;variants=0;alt_plies=0;pgns=[];errors=[]
def push(b,san):
    m=b.parse_san(san)
    actual=b.san(m)
    assert actual.rstrip("+#")==san.rstrip("+#"),(san,actual,b.fen())
    if san.endswith(("+","#")):assert actual==san,(san,actual,b.fen())
    b.push(m)
    return m
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
    for r in data["records"]:
        b=chess.Board(r["fen"]);assert b.is_valid(),(r["id"],b.status())
        if r["example"]<=6:assert tb.probe_wdl(b)==r["expectedWdl"],r["id"]
        game=chess.pgn.Game();game.setup(b);game.headers.update({"Event":"Chess Fundamentals (1921), example "+str(r["example"]),"Site":"ChessLab transcription","White":"Illustrative White","Black":"Illustrative Black","Result":"1-0" if r.get("end")=="mate" else "1/2-1/2" if r.get("end")=="stalemate" else "*"})
        node=game;states=[b.copy()]
        try:
            for san in r["line"]:
                m=push(b,san);node=node.add_variation(m);states.append(b.copy());total+=1
                if r["example"]<=6:
                    val=tb.probe_wdl(b)*(1 if b.turn else -1)
                    assert val==r["expectedWdl"],(san,val)
            if r.get("end")=="mate":assert b.is_checkmate() and not b.turn
            if r.get("end")=="stalemate":assert b.is_stalemate()
            for a in r["alternatives"]:
                b=states[a["at"]].copy();p=chess.pgn.Game();p.setup(chess.Board(r["fen"]));p.headers.update({"Event":"Chess Fundamentals (1921), example "+str(r["example"])+" alternative","Result":"*" });alt_game=p
                for san in r["line"][:a["at"]]:p=p.add_variation(p.board().parse_san(san))
                for san in a["line"]:
                    m=push(b,san);p=p.add_variation(m);alt_plies+=1
                assert not chess.pgn.read_game(io.StringIO(str(alt_game))).errors
                pgns.append(str(alt_game));variants+=1
        except Exception as e:
            errors.append((r["id"],str(e),b.fen()));print("CAPABLANCA_ERROR",errors[-1],flush=True);continue
        pgn=str(game);reparsed=chess.pgn.read_game(io.StringIO(pgn))
        assert not reparsed.errors and len(list(reparsed.mainline_moves()))==len(r["line"])
        pgns.append(pgn)
        print("CAPABLANCA_EXAMPLE_PASS",r["id"],len(r["line"]),flush=True)
assert not errors,errors
(ROOT/"historical-study.pgn").write_text("\n\n".join(pgns)+"\n")
print("CAPABLANCA_CHAPTER_REPLAY_PASS",json.dumps({"examples":21,"sections":8,"mainline_plies":total,"alternative_lines":variants,"alternative_plies":alt_plies,"elementary_exact_roots":6}),flush=True)
