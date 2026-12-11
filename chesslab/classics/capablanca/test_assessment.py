import json,functools,http.server,threading
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as s:
 threading.Thread(target=s.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{s.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844});req=[];err=[]
  p.on("request",lambda x:req.append(x.url));p.on("pageerror",lambda e:err.append(str(e)))
  p.goto(url+"classics/capablanca/assessment.html?example=CF1921-I-04-013");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert not any("stockfish" in x or ".wasm" in x for x in req)
  p.locator("#depth").select_option("10");p.locator("#start").click()
  b=chess.Board(p.locator("#board").get_attribute("data-fen"));m=b.parse_san("Nf6+")
  def move(m):
   u=m.uci();p.locator('#board [data-square="'+u[:2]+'"]').click();p.locator('#board [data-square="'+u[2:4]+'"]').click()
  move(m);p.wait_for_function("document.querySelector('#turn').textContent==='Attempt finished'||document.querySelector('#turn').textContent==='Analysis paused'",timeout=90000)
  assert p.locator("#turn").inner_text()=="Attempt finished",p.locator("#status").inner_text()
  assert "Stockfish" in p.locator("#report").inner_text() and "depth 10" in p.locator("#report").inner_text()
  assert p.locator("#status").inner_text()=="Move accepted."
  p.locator("#review-root").click();assert p.locator("#board").get_attribute("data-fen")==b.fen()
  p.locator("#mode").select_option("exam");p.locator("#start").click()
  assert not p.locator("#hint").is_visible() and not p.locator("#lesson").is_visible()
  wrong=next(x for x in b.legal_moves if x!=m and x.from_square==chess.D3);move(wrong)
  p.wait_for_function("document.querySelector('#turn').textContent==='Attempt finished'||document.querySelector('#turn').textContent==='Analysis paused'",timeout=90000)
  assert p.locator("#turn").inner_text()=="Attempt finished",p.locator("#status").inner_text()
  assert p.evaluate("JSON.parse(localStorage.getItem('chesslab-capablanca-engine-practice-v1')).length")==1
  assert p.evaluate("JSON.parse(localStorage.getItem('chesslab-capablanca-engine-exam-v1')).length")==1
  assert all(x.startswith(url) for x in req) and not err,(req,err)
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  print("CHAPTER2_REAL_STOCKFISH_PASS lazy worker, real local WASM, practice, exam, review",flush=True);browser.close()
