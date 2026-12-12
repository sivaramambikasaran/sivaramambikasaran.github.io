"""Experimental optional engine gate, using pinned package files staged by CI.
No public hosting or automatic engine selection is changed by this test."""
import functools,http.server,threading,os,json,hashlib,time
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BROWSER=os.getenv("CHESSLAB_ENGINE_BROWSER","chromium")
ASSETS=ROOT/"engine-assets"/"19.0.1"
for name in ["stockfish-19-lite.js","stockfish-19-lite.wasm","stockfish-19-single.js","stockfish-19-single.wasm"]:
 p=ASSETS/name;assert p.is_file() and p.stat().st_size>0,name
 print("OPTIONAL_ENGINE_ASSET",name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
class Isolated(http.server.SimpleHTTPRequestHandler):
 def end_headers(self):
  self.send_header("Cross-Origin-Opener-Policy","same-origin")
  self.send_header("Cross-Origin-Embedder-Policy","require-corp")
  super().end_headers()
plain=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
isolated=functools.partial(Isolated,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),plain) as normal,http.server.ThreadingHTTPServer(("127.0.0.1",0),isolated) as coi:
 for server in (normal,coi):threading.Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel="chrome") if BROWSER=="chrome" else getattr(pw,BROWSER).launch()
  for server,requested,effective in [(normal,"lite-threaded","lite-single"),(normal,"full-single","full-single"),(coi,"lite-threaded","lite-threaded")]:
   p=browser.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
   p.goto(f"http://127.0.0.1:{server.server_port}/")
   result=p.evaluate("""async requested=>{
    const {createOptionalEngine}=await import('./learning/engine-variants.mjs');
    const actual={isolated:crossOriginIsolated,shared:typeof SharedArrayBuffer==='function',cores:navigator.hardwareConcurrency};
    const commands=[],messages=[];const {plan,engine}=createOptionalEngine(requested,{
     capabilities:{...actual,cores:Math.max(4,actual.cores)},workerFactory:uri=>{
      const w=new Worker(uri),post=w.postMessage.bind(w);
      w.postMessage=msg=>{commands.push(msg);post(msg)};
      w.addEventListener('message',e=>messages.push(String(e.data)));return w
     }});
    const t=performance.now();try{const row=await engine.search('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',{depth:10});return {actual,plan,row,commands,threadsAdvertised:messages.some(m=>/option name Threads type spin/.test(m)),ms:performance.now()-t}}finally{engine.dispose()}
   }""",requested)
   assert result["plan"]["effective"]==effective,result
   if effective=="lite-threaded":
    assert result["actual"]["isolated"] and result["actual"]["shared"] and result["threadsAdvertised"],result
    assert "setoption name Threads value 2" in result["commands"]
   else:assert not any(c.startswith("setoption name Threads") for c in result["commands"])
   row=result["row"];assert row["depth"]==10 and row["pv"][0]==row["uci"]
   g=chess.Board();san=[]
   for u in row["pv"]:
    m=chess.Move.from_uci(u);assert m in g.legal_moves;san.append(g.san(m));g.push(m)
   assert san==row["sanPV"] and not errors,(result,errors)
   print("OPTIONAL_ENGINE_REAL_SEARCH_PASS",BROWSER,requested,effective,json.dumps(result),flush=True)
   p.close()
  browser.close()
print("OPTIONAL_ENGINE_VARIANTS_ACCEPTANCE_PASS",BROWSER,flush=True)
