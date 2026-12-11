import functools,http.server,threading,json
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];data=json.loads((D/"chapter3.json").read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844});errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto(url+"chapter3.html");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  count=0
  for i,r in enumerate(data["records"]):
   p.locator("#section").select_option(str(r["section"]));p.locator("#example").select_option(str(i))
   for n,line in enumerate([r["line"],*r["variations"]]):
    p.locator("#variation").select_option(str(n));p.locator("#end").click()
    b=chess.Board(r["fen"])
    for san in line:b.push_san(san)
    assert p.locator("#status").inner_text().startswith(f"{len(line)} / {len(line)}")
    for sq in chess.SQUARES:
     piece=b.piece_at(sq);label=chess.square_name(sq)+(f" {'w' if piece.color else 'b'} {piece.symbol().lower()}" if piece else " empty")
     assert p.locator(f'#board [data-square="{chess.square_name(sq)}"]').get_attribute("aria-label")==label
    count+=1
  for r in data["records"]:
   p.goto(url+"recall3.html?example="+r["id"]);p.wait_for_function("document.querySelectorAll('#board button').length===64")
   b=chess.Board(r["fen"]);side=b.turn
   for san in r["line"]:
    m=b.parse_san(san)
    if b.turn==side:
     p.wait_for_function("document.querySelector('#turn').textContent.startsWith('Your turn')")
     u=m.uci();p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
    b.push(m)
   p.wait_for_function("document.querySelector('#turn').textContent==='Attempt finished'")
   assert "Recall completed" in p.locator("#report").inner_text()
   p.locator("#review-line").click();assert p.locator("#board").get_attribute("data-fen")==chess.Board(r["fen"]).fen()
  assert not errors,errors
  print(f"CHAPTER3_STUDY_RECALL_PASS {count} replay lines, 7 full main-line recall runs",flush=True);browser.close()
