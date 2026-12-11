import functools,http.server,threading,json,os
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1]
data=json.loads((D/"chapter3.json").read_text())["records"]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page();p.goto(url+"classics/capablanca/middlegame-pilot.html")
  result=p.evaluate("""async records=>{
   const {PositionEngine}=await import('./engine-assessment.mjs');
   const {practicalReply}=await import('./middlegame-policy.mjs');
   const {Chess}=await import('../../openings/vendor/chess.mjs');
   const e=new PositionEngine(),out=[];
   for(const r of records){
    const depth=10,t=performance.now(),best=await e.search(r.fen,{depth}),fresh=performance.now()-t;
    const t2=performance.now(),again=await e.search(r.fen,{depth}),cached=performance.now()-t2;
    if(JSON.stringify(best)!==JSON.stringify(again))throw Error('Cache mismatch');
    const g=new Chess(r.fen),moves=[];
    for(let i=0;i<8&&!g.isGameOver();i++){
     const a=await e.search(g.fen(),{depth});const u=a.uci;
     moves.push({fen:g.fen(),uci:u,analysis:a});
     g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]});
    }
    const q=new Chess(r.fen),u=best.uci;q.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]});
    const t3=performance.now(),resistance=q.isGameOver()?null:await practicalReply(e,q.fen(),{depth,opponentWidth:3,learnerWidth:3}),policyMs=performance.now()-t3;
    out.push({id:r.id,fen:r.fen,freshMs:fresh,cachedMs:cached,reference:moves,resistance,resistanceFen:q.fen(),policyMs})
   }e.dispose();return out;
  }""",data)
  for r in result:
   board=chess.Board(r["fen"])
   for m in r["reference"]:
    assert board.fen()==m["fen"]
    pv=board.copy()
    for u in m["analysis"]["pv"]:pv.push_uci(u)
    assert m["uci"]==m["analysis"]["pv"][0];board.push_uci(m["uci"])
   if r["resistance"]:
    b=chess.Board(r["resistanceFen"])
    for a in r["resistance"]["results"]:
     assert chess.Move.from_uci(a["uci"]) in b.legal_moves
     pv=b.copy()
     for u in a["engine"]["pv"]:pv.push_uci(u)
    assert chess.Move.from_uci(r["resistance"]["selected"]["uci"]) in b.legal_moves
   print(r["id"],"fresh",round(r["freshMs"],2),"cache",round(r["cachedMs"],2),"policy",round(r["policyMs"],2),flush=True)
  Path(os.environ.get("RUNNER_TEMP",".")).joinpath("chapter3-modern-benchmark.json").write_text(json.dumps(result,indent=2))
  browser.close()
print("CHAPTER3_MODERN_BENCHMARK_PASS",flush=True)
