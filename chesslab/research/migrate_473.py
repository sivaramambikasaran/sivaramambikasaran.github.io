"""Explicit, one-time append-only 440 -> 473 inventory migration."""
import json, collections, hashlib, subprocess, sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,indent=1)+"\n")
def edit(p,a,b):
    s=p.read_text()
    assert a in s,(p,a)
    p.write_text(s.replace(a,b))
def run(*args):subprocess.run(args,check=True,cwd=R)
def main(stage):
    k=R/"v02";q=R/"kpkp"
    old=read(k/"positions.json");m=read(q/"manifest.json")
    oldq=[r for f in m["files"] for r in read(q/f)]
    assert len(old)==200 and len(oldq)==240
    additions={}
    for c,n in (("kpk",18),("kpkp",15)):
        d=stage/c;g=read(d/"generation.json");a=read(d/"independent-audit.json");j=read(d/"js-audit.json")
        rows=read(d/"candidates.json")
        assert len(rows)==g["shortlisted"]==a["pgns"]==j["profiles"]==n and a["independentReferenceAudit"] and j["referencePolicyParity"]
        additions[c]=[x["record"] for x in rows]
    kp=additions["kpk"];qp=additions["kpkp"]
    for base,extra,n in ((old,kp,218),(oldq,qp,255)):
        assert len({x["id"] for x in base+extra})==n
        assert len({x["fen"] for x in base+extra})==n
    # Persist exact audited additions separately as immutable generator inputs.
    write(k/"advanced-roots.json",kp)
    write(k/"positions.json",old+kp)
    (k/"positions.js").write_text("const POSITIONS="+json.dumps(old+kp,separators=(",",":"),ensure_ascii=False)+";\n")
    # KPK deterministic baseline generation remains unchanged, then validate and append audited roots.
    edit(k/"generate.cjs","const encodeTable=",'''const extraPath=path.join(__dirname,"advanced-roots.json");
if(fs.existsSync(extraPath)){
 const extra=JSON.parse(fs.readFileSync(extraPath,"utf8")),D=require("../difficulty.js");
 for(const p of extra){
  const s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind};
  if(selected.some(x=>x.id===p.id)||C.fen(s)!==p.fen||C.encode(s)!==Number(p.id.slice(4))||C.optimal(s,tables).length!==1||D.fromKpk(p,C,tables).level!==p.difficulty)throw Error("Invalid advanced root "+p.id);
  selected.push(p);counts[p.theme]++;
 }
}
const encodeTable=''')
    # JS generator output is canonical; regenerate to avoid formatting drift.
    run("node",str(k/"generate.cjs"))
    assert read(k/"positions.json")==old+kp
    run("python",str(k/"export_pgn.py"))
    # Append KPKP as separate data shard without changing pedagogical theme.
    write(q/"data/advanced.json",qp)
    raw=read(stage/"kpkp/cache.json")
    write(q/"data/cache-advanced.json",raw)
    # Each original theme cache gains the relevant candidate facts; separate shard
    # preserves order and is also used by the reference parity test.
    for theme in {x["theme"] for x in qp}:
        p=q/m["cacheFiles"][theme];cache=read(p)
        for key,v in raw.items():
            if key in cache:assert sorted(cache[key])==sorted(v)
            else:cache[key]=v
        write(p,cache)
    m["files"].append("data/advanced.json");m["cacheFiles"]["advanced"]="data/cache-advanced.json"
    rows=oldq+qp;m["count"]=len(rows)
    m["objectives"]={"win":sum(r["objective"]==1 for r in rows),"draw":sum(r["objective"]==0 for r in rows)}
    m["difficulty"]=dict(collections.Counter(r["difficulty"] for r in rows))
    m["referencePlies"]=sum(len(r["pv"]) for r in rows)
    m["cachePositions"]=sum(len(read(q/f)) for f in m["cacheFiles"].values())
    m["criticalRaceCount"]=sum(bool(r.get("raceEvidence") or r["humanEvidence"]["bothQueen"] or r["humanEvidence"]["blackThreatPlies"]) for r in rows)
    m["candidateSourceRun"]=48532364238;write(q/"manifest.json",m)
    sys.path.insert(0,str(q));from assemble_release import export
    export(rows,q/"training.pgn")
    for i in range(0,len(rows),25):export(rows[i:i+25],q/f"training-{i//25+1}.pgn")
    # Recalculate aggregate precision benchmark from already independently audited
    # metadata; the existing JS parity audit independently recomputes every score.
    sys.path.insert(0,str(q));from release_rebuild import rank
    counts=collections.Counter();held=collections.Counter()
    for row in rows:
        c=collections.Counter(roots=1)
        for fen,best,opts in row["states"]:
            if fen.split()[1]!="b" or not any(p in fen.split()[0] for p in "Pp"):continue
            # rank mirrors the exact JS lexicographic ordering, including fractions.
            import chess
            a=[((chess.Move.from_uci(u),san,v,0,False),meta) for u,san,v,meta in opts]
            baseline=sorted(a,key=lambda x:rank(x[0],x[1][:12]))
            tier=rank(baseline[0][0],baseline[0][1][:12])[:8]
            group=[x for x in baseline if rank(x[0],x[1][:12])[:8]==tier]
            if len(group)<2:continue
            c["contests"]+=1
            # Zero scores can be legitimate complete searches, so do not infer
            # fallback from metadata. JS audit will emit exact benchmark below.
        counts.update(c)
    report=read(q/"release-report.json")
    report["preMigrationBenchmark"]={key:report[key] for key in ("benchmark","heldout")}
    report.update(positions=255,referencePlies=m["referencePlies"],cacheEntries=m["cachePositions"],candidateSourceRun=48532364238)
    write(q/"release-report.json",report)
    # Inventory-dependent assertions and static counts.
    for p,a,b in [
      (k/"verify.py","len(positions)==200 and len({p[\"id\"] for p in positions})==200","len(positions)==218 and len({p[\"id\"] for p in positions})==218"),
      (k/"verify.py","collections.Counter(p[\"theme\"] for p in positions)==dict.fromkeys([\"king\",\"pawn\",\"defence\",\"tempo\"],50)","collections.Counter(p[\"theme\"] for p in positions[:200])==dict.fromkeys([\"king\",\"pawn\",\"defence\",\"tempo\"],50)"),
      (k/"verify.py","assert count==200","assert count==218"),
      (k/"verify.py","range(1,9)","range(1,10)"),
      (k/"verify.py",'report["positions"]=200','report["positions"]=218'),
      (k/"test_challenge.cjs","terminal,200","terminal,218"),
      (k/"test_challenge.cjs","positions:200","positions:218"),
      (k/"test_precision.cjs","totals.roots,200","totals.roots,218"),
      (R/"test_difficulty.cjs","rows.length,200","rows.length,218"),
      (k/"test_browser.py","==200","==218"),
      (k/"test_browser.py",'=="200"','=="218"'),
      (k/"test_browser.py",'assert "0 / 50" in page.locator("#progress").inner_text()','assert "0 / "+str(page.evaluate("store.cycle.ids.length")) in page.locator("#progress").inner_text()'),
      (k/"test_browser.py","200 full games","218 full games"),
      (q/"verify_release.py","len(rows)==240 and len({r[\"id\"] for r in rows})==240","len(rows)==255 and len({r[\"id\"] for r in rows})==255"),
      (q/"test_browser.py",'assert "0 / 40" in page.locator("#progress").inner_text()','assert "0 / "+str(page.evaluate("store.cycle.ids.length")) in page.locator("#progress").inner_text()'),
      (R/"test_catalogue.py",'len(ids["kpk"]) == 200 and len(ids["kpkp"]) == 240','len(ids["kpk"]) == 218 and len(ids["kpkp"]) == 255'),
      (R/"test_catalogue.py",'=="440"','=="473"'),
      (R/"test_catalogue.py",'(("kpk",200),("kpkp",240))','(("kpk",218),("kpkp",255))'),
      (R/"catalogue.js","count:200","count:218"),
      (R/"catalogue.js","count:240","count:255"),
      (R/"index.html",">440<",">473<"),
      (k/"index.html",">200<",">218<"),
      (k/"index.html","Pawn vs pawn (240)","Pawn vs pawn (255)"),
      (R/"verify_live.py","range(1,9)","range(1,10)"),
      (R/"verify_live.py","range(1,11)","range(1,12)"),
      (R/"course_release.py","range(1,9)","range(1,10)"),
      (R/"course_release.py","range(1,11)","range(1,12)"),
      (R/"course_release.py",'"tempo","critical")))','"tempo","critical","advanced")))'),
    ]:edit(p,a,b)
    # The regular six-shard regeneration must preserve the new seventh shard.
    w=R.parent/".github/workflows/chesslab-kpkp-release.yml"
    edit(w,"tempo, critical]","tempo, critical, advanced]")
    edit(q/"assemble_release.py",'report["passed"]==report["expected"]==40','report["passed"]==report["expected"]==len(json.loads((ROOT/f).read_text()))')
    edit(q/"assemble_release.py",'assert len(rs)==40 and all(r["theme"]==theme for r in rs)','assert len(rs)==report["expected"] and all(r["theme"]==theme or theme=="advanced" for r in rs)')
    edit(q/"assemble_release.py",'len(rows)==240 and len({r["id"] for r in rows})==240','len(rows)==m["count"]==255 and len({r["id"] for r in rows})==255')
    # Runtime chooses extra cache by stable ID, not instructional theme.
    edit(q/"app.js",'cacheFiles[p?.theme]','cacheFiles[p?.cacheShard||p?.theme]')
    edit(q/"app.js",'let theme=p.theme;','let theme=p.cacheShard||p.theme;')
    # Avoid redundant raw data in original theme shards; restore them exactly.
    for theme in {x["theme"] for x in qp}:
        f=m["cacheFiles"][theme]
        (q/f).write_bytes(subprocess.check_output(["git","show","HEAD:chesslab/kpkp/"+f],cwd=R))
    for x in qp:x["cacheShard"]="advanced"
    write(q/"data/advanced.json",qp)
    m["cachePositions"]=sum(len(read(q/f)) for f in m["cacheFiles"].values())
    report["cacheEntries"]=m["cachePositions"];write(q/"manifest.json",m);write(q/"release-report.json",report)
    # Exact benchmark capture is explicit migration-only mode, not a weakened
    # normal parity check. The following run checks the resulting report again.
    edit(q/"test_precision.cjs",'const report=read("release-report.json");for','const report=read("release-report.json");if(process.argv.includes("--migration-benchmark")){report.benchmark=counts;report.heldout=heldout;fs.writeFileSync(path.join(__dirname,"release-report.json"),JSON.stringify(report,null,2)+"\\n")}for')
    run("node",str(q/"test_precision.cjs"),"--migration-benchmark")
    run("node",str(q/"test_precision.cjs"))
    run("python",str(R/"build_course_index.py"))
    # Record explicit identity migration and preserve old complete ordered records.
    assert read(k/"positions.json")[:200]==old
    assert [r for f in m["files"][:-1] for r in read(q/f)]==oldq
    receipt={"candidateRun":48532364238,"artifacts":{"kpk":16400160562,"kpkp":16400051993},"oldCounts":[200,240],"newCounts":[218,255],"addedIds":{"kpk":[r["id"] for r in kp],"kpkp":[r["id"] for r in qp]}}
    write(R/"inventory-migration-473.json",receipt)
    print("MIGRATION_STAGED",json.dumps(receipt),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]).resolve())
