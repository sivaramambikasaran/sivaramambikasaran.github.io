import json,functools,http.server,threading
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];data=json.loads((D/"chapter2.json").read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844});errors=[];remote=[];p.on("pageerror",lambda e:errors.append(str(e)));p.on("request",lambda r:remote.append(r.url) if not r.url.startswith(url) else None)
  p.goto(url+"classics/capablanca/recall2.html");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  count=0
  for r in data["records"]:
   if not r["line"]:continue
   p.locator("#example").select_option(r["id"])
   learner=chess.BLACK if r["example"] in (22,23) or r["id"].endswith("-24-b") else chess.WHITE
   for i,line in enumerate([r["line"]]+[r["line"][:a["at"]]+a["line"] for a in r["alternatives"]]):
    p.locator("#variation").select_option(str(i));p.locator("#start").click();b=chess.Board(r["fen"]);decisions=0
    for san in line:
     m=b.parse_san(san)
     if b.turn==learner:
      p.wait_for_function("(fen)=>document.querySelector('#board').dataset.fen===fen&&document.querySelector('#turn').textContent.startsWith('Your turn')",arg=b.fen())
      u=m.uci();p.locator('#board [data-square="'+u[:2]+'"]').click();p.locator('#board [data-square="'+u[2:4]+'"]').click()
      if m.promotion:p.locator("#piece").select_option(u[4]);p.locator("#promote").click()
      decisions+=1
     b.push(m)
    p.wait_for_function("document.querySelector('#turn').textContent==='Attempt finished'")
    assert ("Recall completed." in p.locator("#report").inner_text())==bool(decisions)
    assert p.locator("#board").get_attribute("data-fen")==b.fen()
    count+=1
  assert not remote and not errors,(remote,errors)
  print("CHAPTER2_RECALL_PASS",count,flush=True);browser.close()
