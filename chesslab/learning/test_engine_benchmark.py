"""Real Stockfish comparison benchmark; independent python-chess replay."""
import functools,http.server,threading,os,json,time,urllib.request,statistics
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=os.getenv("CHESSLAB_ENGINE_PUBLIC")
BROWSER=os.getenv("CHESSLAB_ENGINE_BROWSER","chromium")
assets=["learning/book-evaluation.mjs","learning/engine-resources.mjs","learning/line.mjs","learning/line.html","classics/capablanca/engine-assessment.mjs","openings/analysis-cache.mjs"]
if PUBLIC:
 base=PUBLIC.rstrip("/")+"/";deadline=time.monotonic()+600
 while True:
  try:
   for path in assets:
    with urllib.request.urlopen(base+path+"?audit="+str(time.time_ns()),timeout=20) as r:assert r.read()==(ROOT/path).read_bytes(),path
   break
  except Exception:
   if time.monotonic()>=deadline:raise
   time.sleep(10)
 print("ENGINE_PUBLIC_ASSETS_PASS",len(assets),flush=True)
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
fixtures=[([],["e2e4","a2a3"]),(["e2e4"],["e7e5","a7a6"]),(["d2d4","d7d5","c2c4"],["e7e6","g8f6"])]
def verify(fen,rows,moves,depth):
 assert len(rows)==2
 for row,move in zip(rows,moves):
  assert row["depth"]==depth and row["uci"]==move and row["pv"][0]==move
  assert row["kind"] in ("cp","mate") and isinstance(row["value"],int)
  board=chess.Board(fen);san=[]
  for u in row["pv"]:
   m=chess.Move.from_uci(u);assert m in board.legal_moves,(fen,row);san.append(board.san(m));board.push(m)
  assert san==row["sanPV"]
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel="chrome") if BROWSER=="chrome" else getattr(pw,BROWSER).launch()
  page=browser.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto(base)
  results=[]
  for i,(path,moves) in enumerate(fixtures):
   board=chess.Board()
   for u in path:board.push_uci(u)
   fen=board.fen()
   data=page.evaluate("""async({fen,moves,i})=>{
    const {BookEvaluator,compareBook}=await import('./learning/book-evaluation.mjs?v=resources1');
    const {PositionEngine}=await import('./classics/capablanca/engine-assessment.mjs?v=resources1');
    const results={};for(const workers of (i%2?[2,1]:[1,2])){
     const engine=new BookEvaluator(null,{resources:{workers,hashMb:16,totalHashMb:workers*16},adaptive:false,factory:o=>new PositionEngine({...o,persistent:false,memoryCache:false})});
     try{for(const phase of ['cold','warm']){
      let frames=0,gap=0,last=performance.now(),running=true;const tick=now=>{if(!running)return;frames++;gap=Math.max(gap,now-last);last=now;requestAnimationFrame(tick)};requestAnimationFrame(tick);
      const start=performance.now();const rows=await engine.compareAtDepth(fen,...moves,{depth:14});running=false;
      results[workers+'-'+phase]={ms:performance.now()-start,frames,maxFrameGap:gap,rows,verdict:compareBook(...rows)};
     }}finally{engine.dispose()}
    }return results
   }""",{"fen":fen,"moves":moves,"i":i})
   for v in data.values():verify(fen,v["rows"],moves,14);assert v["ms"]>0 and v["frames"]>=0,v
   for phase in ("cold","warm"):
    a,b=data["1-"+phase],data["2-"+phase]
    # Same pinned single-thread engine, fresh game reset and identical hash.
    assert a["verdict"]==b["verdict"],(fen,a,b)
   results.append({k:{n:v[n] for n in ("ms","frames","maxFrameGap","verdict")} for k,v in data.items()})
  # Persist a restricted result; after reload a deliberately unavailable Worker
  # proves the exact cache hit. Different depth/clock must not reuse this row.
  fen=chess.STARTING_FEN
  row=page.evaluate("""async fen=>{const {PositionEngine}=await import('./classics/capablanca/engine-assessment.mjs?v=resources1');const e=new PositionEngine({hashMb:16,persistent:true});try{const row=await e.search(fen,{depth:14,restrict:'e2e4'});if(!e.lastWrite||!await e.lastWrite)throw Error('Persistent cache transaction did not commit');return row}finally{e.dispose()}}""",fen)
  assert page.evaluate("""async fen=>{const {readEngine}=await import('./openings/analysis-cache.mjs?v=realtime6');return !!await readEngine(JSON.stringify(['position-v2','stockfish-19-lite-single-19.0.1',fen,14,'e2e4',16]))}""",fen)
  page.reload()
  # Inspect actual cold IndexedDB availability and duration, separately from the
  # warm cache-hit benchmark. Do not pretend that a missing row is a hit.
  disk=page.evaluate("""async fen=>{const {readEngine}=await import('./openings/analysis-cache.mjs?v=realtime6');const t=performance.now(),rows=await readEngine(JSON.stringify(['position-v2','stockfish-19-lite-single-19.0.1',fen,14,'e2e4',16]));return {rows,ms:performance.now()-t}}""",fen)
  assert disk["rows"]==[row],disk
  print("ENGINE_COLD_PERSISTENT_READ",BROWSER,disk["ms"],flush=True)
  hit=page.evaluate("""async fen=>{const {PositionEngine}=await import('./classics/capablanca/engine-assessment.mjs?v=resources1');let calls=0;const e=new PositionEngine({hashMb:16,persistent:true,factory:()=>{calls++;throw Error('Cache miss')}});const t=performance.now(),row=await e.search(fen,{depth:14,restrict:'e2e4'}),ms=performance.now()-t;let misses=0;for(const [f,d] of [[fen,15],[fen.replace(' 0 1',' 1 1'),14]])try{await e.search(f,{depth:d,restrict:'e2e4'})}catch{misses++}return {row,ms,calls,misses}}""",fen)
  assert hit["row"]==row and hit["calls"]==hit["misses"]==2,hit
  assert not errors,errors
  print("ENGINE_PERSISTENT_EXACT_CACHE_PASS",BROWSER,hit["ms"],flush=True)
  # Zero frame samples means the browser did not deliver a visible animation
  # frame during the search; do not report zero as proof of smooth rendering.
  for phase in ("cold","warm"):
   a=statistics.median(r["1-"+phase]["ms"] for r in results);b=statistics.median(r["2-"+phase]["ms"] for r in results)
   print("ENGINE_BENCHMARK",BROWSER,phase,json.dumps({"sequential_median_ms":a,"parallel_median_ms":b,"speedup":a/b,"samples":len(results),"raw":results}),flush=True)
  browser.close()
print("ENGINE_REAL_EQUAL_DEPTH_LEGAL_PV_AND_VERDICT_PASS",BROWSER,flush=True)
