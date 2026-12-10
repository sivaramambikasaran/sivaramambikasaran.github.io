"""Independent PGN parser, raw tablebase, and terminal-path audit of release 5."""
import argparse, collections, json
from pathlib import Path
import chess, chess.pgn, chess.syzygy
from adjudication import Oracle, terminal, fen, key
from release_rebuild import defended_retention
ROOT=Path(__file__).resolve().parent
def main():
    a=argparse.ArgumentParser();a.add_argument("tables");a.add_argument("--theme");args=a.parse_args()
    m=json.loads((ROOT/"manifest.json").read_text());assert m["replyPolicy"] in (5,6,7)
    rows=[r for f in m["files"] for r in json.loads((ROOT/f).read_text())]
    assert len(rows)==240 and len({r["id"] for r in rows})==240
    counts=collections.Counter();plies=alternatives=raw_count=0
    with chess.syzygy.open_tablebase(args.tables) as tb:
        o=Oracle(tb)
        for theme,filename in m["cacheFiles"].items():
            if args.theme and theme!=args.theme:continue
            raw=json.loads((ROOT/filename).read_text())
            for k,opts in raw.items():
                b=chess.Board(k+" 0 1");assert b.is_valid(),k
                expected={}
                for move in list(b.legal_moves):
                    san=b.san(move);b.push(move)
                    if b.is_checkmate():w,d=-2,0
                    elif b.is_stalemate() or b.is_insufficient_material():w,d=0,0
                    else:w,d=tb.probe_wdl(b),tb.probe_dtz(b)
                    b.pop();expected[move.uci()]=[san,w,d]
                assert expected=={u:[s,w,d] for u,s,w,d in opts},k
                raw_count+=1
            o.raw.update(raw)
        for r in rows:
            if args.theme and r["theme"]!=args.theme:continue
            b=chess.Board(r["fen"]);assert b.is_valid() and b.turn and len(b.piece_map())==4
            assert len(b.pieces(chess.PAWN,chess.WHITE))==len(b.pieces(chess.PAWN,chess.BLACK))==1
            assert o.value(b)==r["objective"]
            assert len(r["pv"])==len(r["states"])
            for i,(f,best,opts) in enumerate(r["states"]):
                assert fen(b)==f and key(b) in o.raw,(r["id"],i)
                assert not terminal(b)
                actual={x.uci():(s,v) for x,s,v,*_ in o.analyze(b)}
                assert actual=={x[0]:(x[1],x[2]) for x in opts},(r["id"],i,"outcomes")
                if m["replyPolicy"]>=6 and not b.turn:
                    for u,san,v,meta in opts:
                        b.push_uci(u)
                        assert len(meta)==(13 if m["replyPolicy"]>=7 else 12) and meta[11]==defended_retention(b,terminal(b)),(r["id"],i,u,"defended retention")
                        b.pop()
                assert best==r["pv"][i] and best in actual
                assert actual[best][1]==(r["objective"] if b.turn else -r["objective"])
                assert actual[best][1]==max(v for _,v in actual.values())
                if i==0:assert sum(v==r["objective"] for _,v in actual.values())==1
                alternatives+=len(opts);plies+=1;b.push_uci(best)
            assert terminal(b)==r["end"],r["id"]
            assert b.is_checkmate() if r["objective"] else (b.is_stalemate() or b.is_insufficient_material() or b.is_repetition(3) or b.halfmove_clock>=100)
            counts[r["objective"]]+=1
        # Parse all main and split files independently; verify results, legal
        # replay, root alternatives, exact correspondence and no extra games.
        for file,chunk in [("training.pgn",rows)]+[(f"training-{i//25+1}.pgn",rows[i:i+25]) for i in range(0,len(rows),25)]:
            with (ROOT/file).open() as stream:
                for r in chunk:
                    g=chess.pgn.read_game(stream);assert g and not g.errors and g.board().fen()==r["fen"],r["id"]
                    assert g.headers["Result"]==("1-0" if r["objective"] else "1/2-1/2")
                    assert [move.uci() for move in g.mainline_moves()]==r["pv"]
                    assert {node.move.uci() for node in g.variations}=={x[0] for x in r["states"][0][2]}
                    b=g.end().board();assert terminal(b)==r["end"],r["id"]
                assert chess.pgn.read_game(stream) is None
    print("RELEASE_VERIFY_PASS",json.dumps(dict(counts=counts,plies=plies,alternatives=alternatives,rawCachePositions=raw_count)),flush=True)
if __name__=="__main__":main()
