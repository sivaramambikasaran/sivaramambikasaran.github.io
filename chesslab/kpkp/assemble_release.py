"""Assemble six independently generated shards, preserving root IDs and objectives."""
import argparse, collections, json, shutil
from pathlib import Path
import chess, chess.pgn
ROOT=Path(__file__).resolve().parent
def export(rows,file):
    with file.open("w") as f:
        for r in rows:
            b=chess.Board(r["fen"]);g=chess.pgn.Game();g.setup(b)
            g.headers["Event"]=r["id"]+" | "+r["theme"]
            g.headers["Site"]="ChessLab original";g.headers["Result"]="1-0" if r["objective"] else "1/2-1/2"
            g.comment="White to move and "+("win" if r["objective"] else "draw")+". Full ending; tactical and precision opponent policy 7."
            node=g
            for i,(f0,u,opts) in enumerate(r["states"]):
                assert b.fen(en_passant="legal")==f0
                m=chess.Move.from_uci(u);assert m in b.legal_moves
                nxt=node.add_variation(m)
                if i==0:
                    for alt,san,v,*_ in opts:
                        if alt!=u:node.add_variation(chess.Move.from_uci(alt),comment={1:"White wins",0:"Draw",-1:"White loses"}[v])
                node=nxt;b.push(m)
            node.comment=r["end"]
            print(g,file=f,end="\n\n")
def critical_count(r):
    seen=set();count=0
    for f,_,opts in r["states"]:
        fields=f.split()
        k=" ".join(fields[:4])
        if fields[1]!="w" or not any(p in fields[0] for p in "Pp") or k in seen:continue
        seen.add(k)
        if len(opts)>1 and sum(x[2]==r["objective"] for x in opts)==1:count+=1
    return count
def main():
    a=argparse.ArgumentParser();a.add_argument("staging");args=a.parse_args();stage=Path(args.staging)
    m=json.loads((ROOT/"manifest.json").read_text())
    previous_policy=m["replyPolicy"]
    old=[r for f in m["files"] for r in json.loads((ROOT/f).read_text())]
    rows=[];cache={};reports=[]
    for f in m["files"]:
        theme=Path(f).stem;folder=stage/theme
        rs=json.loads((folder/f"{theme}.json").read_text());report=json.loads((folder/f"report-{theme}.json").read_text())
        assert report["policy"]==7 and report["passed"]==report["expected"]==len(json.loads((ROOT/f).read_text())) and not report["unresolved"],report
        assert len(rs)==report["expected"] and all(r["theme"]==theme or theme=="advanced" for r in rs)
        rows+=rs;reports.append(report);cache[theme]=f"data/cache-{theme}.json"
        shutil.copyfile(folder/f"{theme}.json",ROOT/f)
        shutil.copyfile(folder/f"cache-{theme}.json",ROOT/cache[theme])
    assert len(rows)==m["count"]==255 and len({r["id"] for r in rows})==255
    assert [(r["id"],r["fen"],r["objective"]) for r in old]==[(r["id"],r["fen"],r["objective"]) for r in rows]
    m.update(replyPolicy=7,runtimeReplyPolicy=7,cacheFiles=cache,referencePlies=sum(len(r["pv"]) for r in rows),
             cachePositions=sum(r["cachePositions"] for r in reports),
             criticalRaceCount=sum(bool(r.get("raceEvidence") or r["humanEvidence"]["bothQueen"] or r["humanEvidence"]["blackThreatPlies"]) for r in rows))
    (ROOT/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    export(rows,ROOT/"training.pgn")
    for i in range(0,len(rows),25):export(rows[i:i+25],ROOT/f"training-{i//25+1}.pgn")
    report={"policy":7,"positions":len(rows),"referencePlies":m["referencePlies"],"cacheEntries":m["cachePositions"],"shards":reports,"changedLines":sum(a["pv"]!=b["pv"] for a,b in zip(old,rows)),"fixture":next(r["pv"] for r in rows if r["id"]=="KPKP-d27a24481549")}
    pairs=[(critical_count(a),critical_count(b)) for a,b in zip(old,rows)]
    report["pairedReferenceComparison"]={"previousPolicy":previous_policy,"roots":len(pairs),
        "previousCritical":sum(a for a,b in pairs),"policy7Critical":sum(b for a,b in pairs),
        "improvedRoots":sum(b>a for a,b in pairs),"worsenedRoots":sum(b<a for a,b in pairs),
        "unchangedRoots":sum(b==a for a,b in pairs),"previousPlies":sum(len(r["pv"]) for r in old)}
    for name in ("benchmark","heldout"):
        totals=collections.Counter()
        for shard in reports:totals.update(shard[name])
        assert totals["policy7Pressure"]>=totals["baselinePressure"]
        report[name]=dict(totals)
    (ROOT/"release-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("ASSEMBLED",json.dumps(report),flush=True)
if __name__=="__main__":main()
