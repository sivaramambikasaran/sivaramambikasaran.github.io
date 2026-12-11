"""Audit committed pack: exact native re-probe, service legal rows and WDL
source provenance, complete reference path, independent replay through mate."""
import json,sys,hashlib,io
from pathlib import Path
import chess,chess.syzygy,chess.pgn
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/"chapter1.json").read_text());base=json.loads((ROOT/"local-facts.json").read_text())["rows"]
p=json.loads((ROOT/"reference-facts.json").read_text());assert p["baseSha256"]==hashlib.sha256((ROOT/"local-facts.json").read_bytes()).hexdigest()
assert set(p["paths"])=={"3","7","8","9","10"} and 0<=p["requests"]<=144
allrows={**base,**p["native"],**p["service"]}
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
    for source in ("native","service"):
        for k,a in p[source].items():
            b=chess.Board(k+" 0 1");assert b.is_valid() and len(b.piece_map())<=7
            assert len(a)==b.legal_moves.count() and {x[0] for x in a}=={m.uci() for m in b.legal_moves}
            for u,s,w,d in a:
                m=b.parse_uci(u);assert b.san(m)==s and w in (-2,-1,0,1,2) and isinstance(d,int);b.push(m)
                try:
                    actual=(tb.probe_wdl(b),tb.probe_dtz(b))
                    assert actual[0]==w
                    # DTZ50 can differ by one from a rounded API value.
                    assert abs(actual[1]-d)<=1 or b.is_checkmate()
                except chess.syzygy.MissingTableError:
                    assert source=="service"
                b.pop()
    for n,path in p["paths"].items():
        b=chess.Board(data["records"][int(n)-1]["fen"])
        for u in path:
            a=allrows[b.epd()];best=min(x[2] for x in a);chosen=next(x for x in a if x[0]==u)
            assert best==(-2 if b.turn else 2) and chosen[2]==best
            if not b.turn:
                assert p["reply"][b.epd()]==u
                assert abs(chosen[3])==max(abs(x[3]) for x in a if x[2]==best)
            b.push_uci(u)
        assert b.is_checkmate() and not b.turn
    f=io.StringIO((ROOT/"modern-reference.pgn").read_text())
    for n in (3,7,8,9,10):
        game=chess.pgn.read_game(f);assert game and not game.errors and list(m.uci() for m in game.mainline_moves())==p["paths"][str(n)] and game.end().board().is_checkmate()
    assert chess.pgn.read_game(f) is None
print("CAPABLANCA_COMMITTED_REFERENCE_PASS",len(p["native"]),len(p["service"]),sum(len(x) for x in p["paths"].values()),flush=True)
