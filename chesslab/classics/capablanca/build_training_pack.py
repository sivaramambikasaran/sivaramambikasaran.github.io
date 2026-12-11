"""Generate bounded reference trajectories with the same local WASM engine and policy as training.
No historical move is forced. Record all analysis facts and exact cached practical choices."""
import functools,http.server,threading,json,os,hashlib
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];records=json.loads((D/"chapter3.json").read_text())["records"]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page();p.goto(url+"middlegame-pilot.html")
  data=p.evaluate("""async records=>{
   const {TrainingEngine}=await import('./middlegame-cache.mjs');
   const {MiddlegameSession}=await import('./middlegame-session.mjs');
   const {Chess}=await import('../../openings/vendor/chess.mjs');
   const engine=new TrainingEngine({record:true}),traces=[];
   for(const r of records)for(const depth of [10,14])for(const opposition of ['strongest','practical']){
    const s=new MiddlegameSession({fen:r.fen,engine,depth,decisions:r.horizon,goal:{type:r.goal,materialGain:r.materialGain},opposition});
    while(!s.snapshot().ended){const a=await engine.search(s.snapshot().fen,{depth});await s.submit(a.uci)}
    traces.push({id:r.id,depth,opposition,...s.snapshot()});
   }
   // Add first historical move and one distinct legal alternative at every root.
   for(const r of records)for(const depth of [10,14]){
    const g=new Chess(r.fen),b=await engine.search(r.fen,{depth}),m=g.move(r.line[0]),h=m.from+m.to+(m.promotion||'');
    const alt=new Chess(r.fen).moves({verbose:true}).map(m=>m.from+m.to+(m.promotion||'')).find(u=>u!==b.uci&&u!==h);
    for(const u of [...new Set([h,alt].filter(Boolean))])for(const opposition of ['strongest','practical']){
     const s=new MiddlegameSession({fen:r.fen,engine,depth,decisions:1,goal:null,opposition});await s.submit(u);
    }
   }
   const pack=engine.export(),auditPack=engine.export({full:true});engine.dispose();return {pack,auditPack,traces};
  }""",records)
  browser.close()
out=Path(os.environ.get("RUNNER_TEMP","."));pack=out/"chapter3-training-pack.json";pack.write_text(json.dumps(data["pack"],separators=(",",":"))+"\n")
(out/"chapter3-training-audit.json").write_text(json.dumps(data["auditPack"],separators=(",",":"))+"\n")
(out/"chapter3-training-traces.json").write_text(json.dumps(data["traces"],separators=(",",":"))+"\n")
print("TRAINING_PACK",len(data["pack"]["facts"]),len(data["pack"]["policies"]),pack.stat().st_size,hashlib.sha256(pack.read_bytes()).hexdigest(),flush=True)
for t in data["traces"]:
 print("TRACE",t["id"],t["depth"],t["opposition"],t["completed"],t["ended"],t["accepted"],t["checkpoint"],flush=True)
