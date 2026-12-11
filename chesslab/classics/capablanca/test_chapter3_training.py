import functools,http.server,threading,json,time
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];data=json.loads((D/"chapter3.json").read_text())["records"]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844});errors=[];p.on("pageerror",lambda e:errors.append(str(e)));lat=[]
  for r in data:
   for mode in ("practice","exam"):
    p.goto(url+"middlegame-pilot.html?example="+r["id"]);p.wait_for_function("document.querySelectorAll('#board button').length===64")
    p.locator("#depth").select_option("10");p.locator("#limit").select_option("2");p.locator("#opposition").select_option("practical" if mode=="practice" else "strongest");p.locator("#mode").select_option(mode);p.locator("#start").click()
    root=chess.Board(r["fen"])
    for i in range(2):
     if p.locator("#turn").inner_text()=="Session finished":break
     b=chess.Board(p.locator("#board").get_attribute("data-fen"))
     u=p.evaluate("""async fen=>{const {PositionEngine}=await import('./engine-assessment.mjs');const e=new PositionEngine();try{return (await e.search(fen,{depth:10})).uci}finally{e.dispose()}}""",b.fen())
     assert chess.Move.from_uci(u) in b.legal_moves
     t=time.perf_counter();p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
     p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000);lat.append((time.perf_counter()-t)*1000)
     assert "Decision not recorded" not in p.locator("#status").inner_text()
     if mode=="exam" and p.locator("#turn").inner_text()!="Session finished":assert p.locator("#feedback").inner_text()==""
    assert p.locator("#turn").inner_text()=="Session finished",(r["id"],mode,p.locator("#status").inner_text())
    rec=p.evaluate("mode=>JSON.parse(localStorage.getItem('chesslab-middlegame-'+mode+'-pilot-v1')).at(-1)",mode)
    assert rec["root"]==root.fen()
    b=root.copy()
    for u in rec["moves"]:b.push_uci(u)
    assert b.fen()==rec["fen"]
    if mode=="practice":assert all(x["resistance"] for x in rec["records"] if x["reply"])
    p.get_by_role("button",name="Review decision 1").click();assert p.locator("#board").get_attribute("data-fen")==root.fen()
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  assert not errors,errors
  print(f"CHAPTER3_FULL_PILOT_PASS 14 practice/exam sessions; {len(lat)} timed learner actions; maximum {max(lat):.1f} ms",flush=True);browser.close()
