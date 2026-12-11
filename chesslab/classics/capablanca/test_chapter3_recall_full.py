"""All selected historical variations in practice and examination, including full replay."""
import functools,http.server,threading,json
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];data=json.loads((D/"chapter3.json").read_text())["records"]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844});count=0;err=[];p.on("pageerror",lambda e:err.append(str(e)))
  for r in data:
   for i,line in enumerate([r["line"],*r["variations"]]):
    for mode in ("practice","exam"):
     p.goto(url+"recall3.html?example="+r["id"]);p.wait_for_function("document.querySelectorAll('#board button').length===64")
     p.locator("#variation").select_option(str(i));p.locator("#mode").select_option(mode);p.locator("#start").click()
     if mode=="exam":assert not p.locator("#hint").is_visible() and not p.locator("#lesson").is_visible()
     b=chess.Board(r["fen"]);side=b.turn
     for san in line:
      m=b.parse_san(san)
      if b.turn==side:
       p.wait_for_function("document.querySelector('#turn').textContent.startsWith('Your turn')")
       u=m.uci();p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
      b.push(m)
     p.wait_for_function("document.querySelector('#turn').textContent==='Attempt finished'")
     assert "Recall completed" in p.locator("#report").inner_text()
     p.locator("#review-line").click();assert p.locator("#board").get_attribute("data-fen")==chess.Board(r["fen"]).fen()
     for _ in line:p.locator("#next").click()
     assert p.locator("#board").get_attribute("data-fen")==b.fen()
     count+=1
  assert count==32 and not err,err;browser.close()
print("CHAPTER3_FULL_RECALL_PASS 32 practice/exam variations and full replay",flush=True)
