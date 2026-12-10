"""Separate candidate audit: independent python-chess legal replay and Syzygy probes.
No candidate is admitted to the active inventory by this research workflow.
"""
import argparse, collections, json, sys
from pathlib import Path
import chess, chess.pgn, chess.syzygy
ROOT=Path(__file__).resolve().parents[1]
def signature(b):
    a=tuple(sorted((p.symbol(),s) for s,p in b.piece_map().items()))
    c=tuple(sorted((p.symbol(),s^7) for s,p in b.piece_map().items()))
    return min(a,c)
def actual(u,mirror):
    m=chess.Move.from_uci(u)
    return chess.Move(chess.square_mirror(m.from_square),chess.square_mirror(m.to_square),promotion=m.promotion) if mirror else m
def terminal(b):
    return b.is_checkmate() or b.is_stalemate() or b.is_insufficient_material() or b.is_repetition(3) or b.halfmove_clock>=100
def exact_kpk(b,tb):
    if b.is_checkmate():return not b.turn
    if b.is_stalemate() or b.is_insufficient_material():return False
    v=tb.probe_wdl(b)
    return v>0 if b.turn else v<0
def verify_kpk_options(b,opts,tb):
    expected={}
    for m in list(b.legal_moves):
        san=b.san(m);b.push(m);expected[m.uci()]=(san,exact_kpk(b,tb));b.pop()
    assert expected=={u:(s,w) for u,s,w in opts},b.fen()
    return len(expected)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("course",choices=("kpk","kpkp"));ap.add_argument("tables");ap.add_argument("stage",type=Path);a=ap.parse_args()
    rows=json.loads((a.stage/"candidates.json").read_text());gen=json.loads((a.stage/"generation.json").read_text())
    assert gen["shortlisted"]==len(rows)
    if a.course=="kpk":
        sys.path.insert(0,str(ROOT/"v02"));from export_pgn import export
        old=json.loads((ROOT/"v02/positions.json").read_text())
    else:
        sys.path.insert(0,str(ROOT/"kpkp"));from assemble_release import export
        from adjudication import Oracle, fen, terminal as oracle_terminal
        from release_rebuild import defended_retention
        m=json.loads((ROOT/"kpkp/manifest.json").read_text())
        old=[r for f in m["files"] for r in json.loads((ROOT/"kpkp"/f).read_text())]
    used={signature(chess.Board(r["fen"])) for r in old};ids={r["id"] for r in old}
    report=collections.Counter()
    with chess.syzygy.open_tablebase(a.tables,load_dtz=a.course=="kpkp") as tb:
        if a.course=="kpkp":
            # Audit the raw cache independently of stored metadata before replay.
            raw=json.loads((a.stage/"cache.json").read_text());o=Oracle(tb)
            for k,opts in raw.items():
                b=chess.Board(k+" 0 1");assert b.is_valid(),k
                expected={}
                for move in list(b.legal_moves):
                    s=b.san(move);b.push(move)
                    if b.is_checkmate():w,d=-2,0
                    elif b.is_stalemate() or b.is_insufficient_material():w,d=0,0
                    else:w,d=tb.probe_wdl(b),tb.probe_dtz(b)
                    b.pop();expected[move.uci()]=[s,w,d]
                assert expected=={u:[s,w,d] for u,s,w,d in opts},k
                report["rawCachePositions"]+=1
            # Fresh oracle: do not use candidate cache for outcome checks.
        for item in rows:
            r=item["record"];p=item["profile"];proof=item["screen"]
            assert p["level"] in ("expert","master") and p["critical"]>=(7 if p["level"]=="master" else 4)
            assert p["score"]>=(34 if p["level"]=="master" else 22)
            assert proof.get("pass",proof.get("pass_")) and not proof.get("unresolved") and proof["nodes"]<=proof["budget"]
            assert proof["required"]==(7 if p["level"]=="master" else 4)
            b=chess.Board(r["fen"]);sig=signature(b)
            assert b.is_valid() and sig not in used and r["id"] not in ids
            used.add(sig);ids.add(r["id"])
            if a.course=="kpk":
                win=not bool(r["t"]);assert exact_kpk(b,tb)==win
                assert len(b.piece_map())==3 and b.turn==win
                assert len(r["pv"])==len(item["audit"])
                assert sum(x["win"]==win for x in r["moves"])==1
                assert {x["uci"]:(x["san"],x["win"]) for x in r["moves"]}=={u:(s,w) for u,s,w in item["audit"][0]["moves"]}
                for step,row in zip(r["pv"],item["audit"]):
                    assert not terminal(b)
                    assert b.fen().split()[:4]==row["fen"].split()[:4]
                    report["referenceAlternatives"]+=verify_kpk_options(b,row["moves"],tb)
                    m=chess.Move.from_uci(step["uci"]);assert m in b.legal_moves and b.san(m)==step["san"]
                    b.push(m);assert exact_kpk(b,tb)==win
                    report["plies"]+=1
                assert terminal(b) and b.is_checkmate()==win
                for row in proof["proof"]:
                    b0=chess.Board(row["fen"]);assert b0.is_valid()
                    report["branchAlternatives"]+=verify_kpk_options(b0,row["moves"],tb)
            else:
                assert b.turn and len(b.pieces(chess.PAWN,chess.WHITE))==len(b.pieces(chess.PAWN,chess.BLACK))==1
                assert o.value(b)==r["objective"] and len(r["states"])==len(r["pv"])
                for i,(f,u,opts) in enumerate(r["states"]):
                    assert fen(b)==f and not oracle_terminal(b)
                    actual_opts={m.uci():(s,v) for m,s,v,*_ in o.analyze(b)}
                    assert actual_opts=={x[0]:(x[1],x[2]) for x in opts}
                    if not i:assert sum(v==r["objective"] for _,v in actual_opts.values())==1
                    if not b.turn:
                        for u0,_,_,meta in opts:
                            b.push_uci(u0);assert len(meta)==13 and meta[11]==defended_retention(b,oracle_terminal(b));b.pop()
                    assert u==r["pv"][i] and actual_opts[u][1]==max(v for _,v in actual_opts.values())==(r["objective"] if b.turn else -r["objective"])
                    report["referenceAlternatives"]+=len(opts);report["plies"]+=1;b.push_uci(u)
                assert oracle_terminal(b)==r["end"] and b.is_checkmate()==bool(r["objective"])
            report[p["level"]]+=1
            report["win" if (not r["t"] if a.course=="kpk" else r["objective"]) else "draw"]+=1
    pgn=a.stage/"training.pgn";export([x["record"] for x in rows],pgn)
    with pgn.open() as f:
        for item in rows:
            r=item["record"];g=chess.pgn.read_game(f);assert g and not g.errors
            mirror=a.course=="kpk" and bool(r["t"]);b=chess.Board(r["fen"])
            if mirror:b=b.mirror()
            assert g.board().fen()==b.fen() and b.turn
            pv=[x["uci"] for x in r["pv"]] if a.course=="kpk" else r["pv"]
            assert list(g.mainline_moves())==[actual(u,mirror) for u in pv]
            opts=[x["uci"] for x in r["moves"]] if a.course=="kpk" else [x[0] for x in r["states"][0][2]]
            assert {n.move for n in g.variations}=={actual(u,mirror) for u in opts}
            assert terminal(g.end().board());report["pgns"]+=1
        assert chess.pgn.read_game(f) is None
    result=dict(course=a.course,independentReferenceAudit=True,**report)
    (a.stage/"independent-audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print("CANDIDATE_INDEPENDENT_AUDIT",json.dumps(result),flush=True)
if __name__=="__main__":main()
