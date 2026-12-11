"""Generate complete legal-move rows from locally downloaded Syzygy tables.
No remote queries. Missing material dependencies omit entire positions.
Generate bounded modern reference branches independently of historical lines.
"""
import json,sys
from pathlib import Path
import chess,chess.syzygy
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/"chapter1.json").read_text())
rows={}
def key(b):return b.epd()
def facts(tb,b):
    if b.is_game_over():return None
    k=key(b)
    if k in rows:return rows[k]
    a=[]
    try:
        for m in b.legal_moves:
            san=b.san(m);b.push(m)
            try:
                w=tb.probe_wdl(b);d=tb.probe_dtz(b)
                a.append([m.uci(),san,w,d])
            finally:b.pop()
    except chess.syzygy.MissingTableError:return None
    if not a:return None
    assert len(a)==b.legal_moves.count()
    rows[k]=a
    return a
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
    for r in data["records"]:
        if r["example"] not in [3,7,8]:continue
        initial=chess.Board(r["fen"])
        for line in [r["line"]]+[r["line"][:a["at"]]+a["line"] for a in r["alternatives"]]:
            b=initial.copy()
            for san in line:
                facts(tb,b);b.push_san(san)
            facts(tb,b)
        # Deterministic independently solved modern path; local alternatives at each node.
        b=initial.copy()
        for ply in range(150):
            if b.is_game_over(claim_draw=True):break
            a=facts(tb,b)
            if not a:break
            best=min(x[2] for x in a);eligible=[x for x in a if x[2]==best]
            def rank(x):
                m=chess.Move.from_uci(x[0])
                return (0 if best==-2 and b.is_zeroing(m) else 1,abs(x[3]) if best<0 else -abs(x[3]) if best>0 else 0,x[0])
            b.push_uci(min(eligible,key=rank)[0])
        print("LOCAL_REFERENCE",r["example"],ply,b.outcome(claim_draw=True),flush=True)
    # independent exact re-probe every emitted move, SAN, and full coverage.
    for k,a in rows.items():
        b=chess.Board(k+" 0 1")
        assert len(a)==b.legal_moves.count()
        assert {x[0] for x in a}=={m.uci() for m in b.legal_moves}
        for u,s,w,d in a:
            m=b.parse_uci(u);assert b.san(m)==s;b.push(m)
            assert (w,d)==(tb.probe_wdl(b),tb.probe_dtz(b));b.pop()
    assert key(chess.Board(data["records"][2]["fen"])) in rows
out={"version":1,"source":"Local Syzygy WDL/DTZ independently replayed by python-chess","rows":rows}
(ROOT/"local-facts.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
print("CAPABLANCA_LOCAL_PACK_PASS",len(rows),sum(map(len,rows.values())),flush=True)
