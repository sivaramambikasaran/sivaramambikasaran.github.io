"""Validate the published corpus against python-chess and independent local Syzygy."""
import collections, json, sys
from pathlib import Path
import chess, chess.pgn, chess.syzygy
from generate import analyze, value, terminal, fen, THEMES
from challenge import ranked as ranked_v2
from human import ranked as ranked_v3
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/"manifest.json").read_text())
if manifest.get("replyPolicy",0)>=5:
    from verify_release import main
    main();sys.exit(0)
data=[r for f in manifest["files"] for r in json.loads((ROOT/f).read_text())]
assert len(data)==manifest["count"] and len({r["id"] for r in data})==len(data)
assert collections.Counter(r["theme"] for r in data)==dict.fromkeys((*THEMES,"critical"),40)
counts=collections.Counter();plies=0
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
    for r in data:
        b=chess.Board(r["fen"]);assert b.is_valid() and b.turn==chess.WHITE
        assert b.piece_map().values() and len(b.piece_map())==4
        assert len(b.pieces(chess.PAWN,chess.WHITE))==len(b.pieces(chess.PAWN,chess.BLACK))==1
        assert value(b,tb)==r["objective"] and r["objective"] in (0,1)
        assert len(r["pv"])==len(r["states"])
        for i,(f,best,moves) in enumerate(r["states"]):
            assert fen(b)==f,(r["id"],i)
            actual={m.uci():(san,v) for m,san,v,*_ in analyze(b,tb)}
            assert actual=={m[0]:(m[1],m[2]) for m in moves},(r["id"],i,"move outcomes")
            assert best==r["pv"][i] and best in actual
            if manifest.get("replyPolicy",0)>=2 and not b.turn:
                ranked=ranked_v3 if manifest["replyPolicy"]>=3 else ranked_v2
                ordering=ranked(b,tb,analyze(b,tb))
                assert best==ordering[0][0][0].uci(),(r["id"],i,"challenge ranking")
                expected_meta={x[0].uci():meta for x,meta in ordering}
                assert all(m[3]==expected_meta[m[0]] for m in moves),(r["id"],i,"pressure metrics")
            expected=r["objective"] if b.turn else -r["objective"]
            assert actual[best][1]==expected
            if i==0:assert sum(v==expected for _,v in actual.values())==1
            b.push_uci(best);plies+=1
            if i+1<len(r["states"]):assert not terminal(b)
        assert terminal(b)==r["end"]
        assert b.is_checkmate() if r["objective"] else not b.is_checkmate()
        counts[r["objective"]]+=1
    for file,chunk in [("training.pgn",data)]+[(f"training-{i+1}.pgn",data[i*25:(i+1)*25]) for i in range((len(data)+24)//25)]:
        with (ROOT/file).open() as f:
            for r in chunk:
                g=chess.pgn.read_game(f);assert g and not g.errors and g.board().fen()==r["fen"]
                assert [m.uci() for m in g.mainline_moves()]==r["pv"]
                assert {n.move.uci() for n in g.variations}=={m[0] for m in r["states"][0][2]}
            assert chess.pgn.read_game(f) is None
print("PASS: all published KPKP positions, legal alternatives, WDL/DTZ reference variations, terminal results and master/split PGNs.",dict(counts),"plies",plies)
