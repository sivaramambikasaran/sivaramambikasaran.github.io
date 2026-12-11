import functools,http.server,threading
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844});requests=[];errors=[]
  p.on("request",lambda r:requests.append(r.url));p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto(url+"classics/capablanca/middlegame-pilot.html");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert not any("stockfish" in r or ".wasm" in r for r in requests)
  p.locator("#depth").select_option("10");p.locator("#limit").select_option("2");p.locator("#mode").select_option("exam");p.locator("#start").click()
  root=chess.Board(p.locator("#board").get_attribute("data-fen"))
  def play(m):
   u=m.uci();p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
   p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000)
  play(root.parse_san("Nxc6"))
  assert "1 / 2 decisions" in p.locator("#progress").inner_text(),p.locator("#status").inner_text()
  assert p.locator("#feedback").inner_text()=="" and not p.locator("#lesson").is_visible()
  pos=chess.Board(p.locator("#board").get_attribute("data-fen"));assert pos.turn==root.turn and pos!=root
  play(next(m for m in pos.legal_moves if not m.promotion))
  assert p.locator("#turn").inner_text()=="Session finished",p.locator("#status").inner_text()
  assert "2 / 2 decisions" in p.locator("#progress").inner_text()
  saved=p.evaluate("JSON.parse(localStorage.getItem('chesslab-middlegame-exam-pilot-v1'))[0]")
  b=root.copy()
  for u in saved["moves"]:b.push_uci(u)
  assert b.fen()==saved["fen"] and len(saved["records"])==2
  assert all("Stockfish" in r["grade"]["best"]["version"] for r in saved["records"])
  p.get_by_role("button",name="Review decision 1").click();assert p.locator("#board").get_attribute("data-fen")==root.fen()
  assert all(r.startswith(url) for r in requests) and not errors,(requests,errors)
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  print("MIDDLEGAME_REAL_WORKER_PILOT_PASS",flush=True);browser.close()
