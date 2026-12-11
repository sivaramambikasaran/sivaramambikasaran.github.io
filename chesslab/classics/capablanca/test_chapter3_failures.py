"""Browser cancellation, actual local worker failure, and legal alternative examination."""
import functools,http.server,threading
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844})
  p.goto(url+"middlegame-pilot.html?example=CF1921-III-17-44");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  p.locator("#depth").select_option("18");p.locator("#limit").select_option("2");p.locator("#start").click()
  fen=p.locator("#board").get_attribute("data-fen");u=next(iter(chess.Board(fen).legal_moves)).uci()
  p.evaluate("""u=>{document.querySelector('[data-square="'+u.slice(0,2)+'"]').click();document.querySelector('[data-square="'+u.slice(2,4)+'"]').click();document.querySelector('#abort').click()}""",u)
  assert p.locator("#board").get_attribute("data-fen")==fen and "cancelled" in p.locator("#status").inner_text().lower()
  assert p.locator("#progress").inner_text().startswith("0 /")
  p.route("**/stockfish-19-lite-single.js",lambda r:r.abort())
  def move(u):
   p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
   p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000)
  move(u)
  assert "Decision not recorded" in p.locator("#status").inner_text()
  assert p.locator("#board").get_attribute("data-fen")==fen and p.locator("#progress").inner_text().startswith("0 /")
  p.unroute("**/stockfish-19-lite-single.js")
  p.locator("#mode").select_option("exam");p.locator("#start").click()
  assert not p.locator("#lesson").is_visible() and "Deflect" not in p.locator("#title").inner_text()
  bad=p.evaluate("""async fen=>{const {PositionEngine}=await import('./engine-assessment.mjs');const {Chess}=await import('../../openings/vendor/chess.mjs');const e=new PositionEngine();try{const best=await e.search(fen,{depth:18});for(const m of new Chess(fen).moves({verbose:true})){const u=m.from+m.to+(m.promotion||'');if(u!==best.uci&&!(await e.grade(fen,u,{depth:18})).accepted)return u}throw Error('No rejected legal alternative')}finally{e.dispose()}}""",fen)
  move(bad)
  if p.locator("#turn").inner_text()!="Session finished":
   assert p.locator("#feedback").inner_text()==""
   f=p.locator("#board").get_attribute("data-fen");u=p.evaluate("""async fen=>{const {PositionEngine}=await import('./engine-assessment.mjs');const e=new PositionEngine();try{return (await e.search(fen,{depth:18})).uci}finally{e.dispose()}}""",f);move(u)
  assert p.locator("#turn").inner_text()=="Session finished"
  t=p.evaluate("JSON.parse(localStorage.getItem('chesslab-middlegame-exam-pilot-v1')).at(-1)")
  assert not t["records"][0]["grade"]["accepted"] and t["precision"]["failures"]>=1
  p.locator("#replay").click();assert p.locator("#board").get_attribute("data-fen")==fen
  browser.close()
print("CHAPTER3_FAILURES_PASS cancellation, worker failure rollback, legal examination inaccuracy, replay",flush=True)
