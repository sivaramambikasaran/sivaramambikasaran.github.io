"""Actual cache-only session replay for every covered decision; browser UI timing
on selected non-reference alternatives. No engine factory permitted in exhaustive
test; preserve full-depth grades, legal opposition and checkpoint behavior."""
import functools,http.server,threading,json,statistics
import chess
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1]
cov=json.loads((D/"cache3"/"coverage.json").read_text())
records=json.loads((D/"chapter3.json").read_text())["records"]
base=json.loads((D/"chapter3-training-pack.json").read_text())
shards={r["id"]:json.loads((D/"cache3"/(r["id"]+".json")).read_text()) for r in records}
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page();p.goto(url+"middlegame-pilot.html")
  result=p.evaluate("""async ({cov,base,shards})=>{
   const {TrainingEngine,combineTrainingPacks}=await import('./middlegame-cache.mjs');
   const {MiddlegameSession}=await import('./middlegame-session.mjs');
   const {Chess}=await import('../../openings/vendor/chess.mjs');
   const fail={search(){throw Error('Unexpected uncached search')},dispose(){}};
   let count=0,practical=0;
   for(const root of [...cov.roots,...cov.branches]){
    const engine=new TrainingEngine({engine:fail,pack:combineTrainingPacks(base,shards[root.id])});
    for(const r of root.rows){
     const s=new MiddlegameSession({fen:root.fen,engine,depth:14,decisions:1});
     const a=await s.submit(r.uci);if(a.fen!==r.after||a.records[0].grade.accepted!==r.accepted||a.records[0].grade.best.depth!==14||a.records[0].grade.played.depth!==14)throw Error('Cached decision differs '+root.id+' '+r.uci);count++;
     // Every legal move also has a cached practical or cached strongest fallback.
     const t=new MiddlegameSession({fen:root.fen,engine,depth:14,decisions:1,opposition:'practical'}),q=await t.submit(r.uci);
     const rec=q.records[0];if(rec.grade.accepted!==r.accepted||rec.grade.best.depth!==14)throw Error('Practical grading differs');
     if(rec.resistance?.fallback&&q.fen!==r.after)throw Error('Fallback differs');
     if(!rec.resistance?.fallback&&rec.resistance&&rec.resistance.selected.uci!==rec.reply)throw Error('Policy reply differs');
     practical++;
    }
    if(engine.stats().misses)throw Error('Cache miss '+root.id)
   }
   return {count,practical}
  }""",{"cov":cov,"base":base,"shards":shards});p.close()
  print("EXHAUSTIVE_CACHE_SESSIONS",result,flush=True)
  times=[];frames=[]
  for root in cov["roots"]:
   for mode in ("strongest","practical"):
    for u in root["selected"]:
     branch=next((x for x in cov["branches"] if x["id"]==root["id"] and x["first"]==u and x["mode"]==mode),None)
     if not branch:continue
     p=browser.new_page(viewport={"width":390,"height":844});req=[];err=[]
     p.on("request",lambda r:req.append(r.url));p.on("pageerror",lambda e:err.append(str(e)))
     p.goto(url+"middlegame-pilot.html?example="+root["id"]);p.wait_for_function("document.querySelector('#board').dataset.packReady==='ready'")
     p.locator("#limit").select_option("2");p.locator("#opposition").select_option(mode);p.locator("#start").click()
     p.wait_for_function("document.querySelector('#board').dataset.packReady==='ready'")
     # Pick a second move that is not the preferred move whenever possible.
     second=next((r for r in branch["rows"] if r["uci"]!=branch["best"]),branch["rows"][0])
     for i,m in enumerate([u,second["uci"]]):
      if p.locator("#turn").inner_text()=="Session finished":break
      p.locator(f'#board [data-square="{m[:2]}"]').click();p.locator(f'#board [data-square="{m[2:4]}"]').click()
      p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000)
      assert "Decision not recorded" not in p.locator("#status").inner_text()
      assert p.locator("#board").get_attribute("data-last-cached")=="true",(root["id"],mode,m)
      times.append(float(p.locator("#board").get_attribute("data-last-action-ms")))
      p.evaluate("new Promise(r=>requestAnimationFrame(()=>r()))");frames.append(float(p.locator("#board").get_attribute("data-last-frame-ms")))
      if i==0:assert p.locator("#board").get_attribute("data-fen")==branch["fen"]
     assert not any("stockfish" in r or ".wasm" in r for r in req),req
     assert not err and p.evaluate("document.documentElement.scrollWidth<=innerWidth"),err
     p.close()
  # Natural misses after an unselected first move: root and reply are cached,
  # second learner alternative is genuinely absent from the supplemental pack.
  misses=[]
  for root in cov["roots"]:
   known={tuple(x[:3]):x[3] for x in base["facts"]+shards[root["id"]]["facts"]}
   covered={x["fen"] for x in cov["branches"] if x["id"]==root["id"]}
   first=None;second=None
   for x in root["rows"]:
    if x["uci"] in root["selected"] or not x["reply"] or not x["endpoint"] or x["after"] in covered:continue
    b=chess.Board(x["after"]);best=known.get((b.fen(),14,""))
    if not best:continue
    options=[m.uci() for m in b.legal_moves if m.uci()!=best["uci"] and (b.fen(),14,m.uci()) not in known]
    if options:first=x;second=options[0];break
   if not first:continue
   p=browser.new_page(viewport={"width":390,"height":844})
   p.goto(url+"middlegame-pilot.html?example="+root["id"]);p.wait_for_function("document.querySelector('#board').dataset.packReady==='ready'")
   p.locator("#limit").select_option("2");p.locator("#start").click();p.wait_for_function("document.querySelector('#board').dataset.packReady==='ready'")
   for i,u in enumerate([first["uci"],second]):
    p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
    p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000)
    assert "Decision not recorded" not in p.locator("#status").inner_text()
    if i==0:assert p.locator("#board").get_attribute("data-last-cached")=="true"
    else:
     assert p.locator("#board").get_attribute("data-last-cached")=="false"
     misses.append(float(p.locator("#board").get_attribute("data-last-action-ms")))
   saved=p.evaluate("JSON.parse(localStorage.getItem('chesslab-middlegame-practice-pilot-v1')).at(-1)")
   assert saved["records"][-1]["grade"]["best"]["depth"]==14 and saved["records"][-1]["grade"]["played"]["depth"]==14
   p.close()
  assert len(misses)>=5
  print("NATURAL_DEFAULT14_MISS",len(misses),"median",round(statistics.median(misses),1),"max",round(max(misses),1),flush=True)
  browser.close()
q=sorted(times)
print("ALTERNATIVE_CACHE_UI",len(q),"median",round(statistics.median(q),1),"p95",round(q[int(.95*(len(q)-1))],1),"max",round(max(q),1),"under100",sum(x<100 for x in q),"next-frame-max",round(max(frames),1),flush=True)
assert max(q)<100,("cached latency acceptance failed",max(q))
