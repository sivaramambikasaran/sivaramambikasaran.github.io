"""Independently verify named opening roots and the board-only UI.
No opening frequency ranking or complete prepared course is implied."""
import functools,http.server,threading,json,re
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parent
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/openings/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":1440,"height":900});errors=[];requests=[]
  p.on("pageerror",lambda e:errors.append(str(e)));p.on("request",lambda r:requests.append(r.url))
  p.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
  p.goto(url);p.wait_for_function("document.querySelectorAll('.opening-card').length>=30")
  roots=p.evaluate("async()=> (await import('./opening-roots.mjs')).OPENINGS")
  assert len(roots)==31 and len({r['id'] for r in roots})==31
  for r in roots:
   b=chess.Board()
   for san,u in zip(r["san"].split(),r["path"],strict=True):
    m=b.parse_san(san);assert m.uci()==u;b.push(m)
   assert b.fen()==r["fen"],r["name"]
  assert p.locator(".repertoire-card").count()==2 and p.locator(".cl-global-brand img").evaluate("(i)=>i.complete&&i.naturalWidth>0")
  p.locator("#opening-search").fill("Najdorf");assert p.locator(".opening-card").count()==1
  p.locator("#opening-side").select_option("black")
  card=p.locator('[data-opening="najdorf"]')
  assert "color=black" in card.get_by_role("link",name="Build repertoire").get_attribute("href")
  href=card.get_by_role("link",name="Build repertoire").get_attribute("href")
  p.goto(url+href+"&manual=1");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert "Najdorf" in p.locator("#workspace-root").inner_text() and p.locator("#color").input_value()=="black"
  assert p.locator("#fen").text_content().strip()==next(r["fen"] for r in roots if r["id"]=="najdorf"),(p.locator("#fen").text_content(),next(r["fen"] for r in roots if r["id"]=="najdorf"))
  assert p.locator("#back").is_disabled()
  before=p.evaluate("({fen:document.querySelector('#fen').textContent,storage:localStorage.getItem('chesslab-opening-studio-v1')})")
  p.locator(".monk-toggle").click()
  assert p.locator("#board").is_visible() and not p.locator(".recommendation-panel").is_visible() and not p.locator(".quickbar").is_visible()
  assert p.locator(".monk-exit").is_visible()
  p.keyboard.press("Escape")
  assert p.locator(".recommendation-panel").is_visible()
  assert p.evaluate("({fen:document.querySelector('#fen').textContent,storage:localStorage.getItem('chesslab-opening-studio-v1')})")==before
  p.wait_for_function("document.querySelector(\'.cl-global-brand img\')?.complete && document.querySelector(\'.cl-global-brand img\').naturalWidth>0")
  assert not p.locator(".workspace-sidebar").is_visible()
  assert not p.locator(".overview-tools").evaluate("(e)=>e.open")
  # Link propagates exact opening root and colour. No saved lines are invented.
  p.goto(url+"drill.html?root=najdorf&color=black&mode=practice")
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert p.locator("#drill-root").input_value()=="najdorf" and p.locator("#drill-color").input_value()=="black"
  p.locator("#drill-start").click()
  assert "coverage gap" in p.locator("#drill-report").inner_text()
  p.locator(".monk-toggle").click();assert not p.locator(".recommendation-panel").is_visible()
  p.locator(".monk-exit").click();assert "coverage gap" in p.locator("#drill-report").inner_text()
  # Active practice: seed one legal saved continuation and a prepared endpoint.
  p.goto(url+"studio.html?root=italian&color=black&manual=1")
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  p.evaluate("""async()=>{const m=await import('./model.mjs');const {rootPath}=await import('./opening-roots.mjs');const root=rootPath('italian'),g=m.makeGame(root),graph=m.emptyGraph(),s=m.emptyStudy();m.addEdge(graph,'black',g,'f8c5');m.togglePrepared(s,'black',[...root,'f8c5']);localStorage.setItem(m.STORAGE,JSON.stringify(graph));localStorage.setItem(m.STUDY_STORAGE,JSON.stringify(s));}""")
  p.goto(url+"drill.html?root=italian&color=black&mode=exam");p.locator("#drill-start").click()
  assert not p.locator("#drill-hint").is_visible()
  p.locator(".monk-toggle").click()
  p.locator('#board [data-square="f8"]').click();p.locator('#board [data-square="c5"]').click()
  p.wait_for_function("document.querySelector('#drill-turn').textContent==='Drill complete'")
  p.keyboard.press("Escape")
  assert "Unassisted recall success" in p.locator("#drill-report").inner_text()
  p.set_viewport_size({"width":375,"height":812});p.goto(url);p.wait_for_function("document.querySelectorAll('.opening-card').length===31")
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  p.goto(url+"studio.html?root=italian&color=white&manual=1");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  p.locator(".monk-toggle").click();assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  assert p.locator("#board").bounding_box()["width"]>=300
  p.keyboard.press("Escape")
  assert not errors,errors
  assert not any(".wasm" in u or "stockfish-19" in u for u in requests),requests
  browser.close()
print("OPENING_FOCUS_PASS 31 independently replayed roots; library, logo, named drill, no storage change, Monk Mode, mobile",flush=True)
