"""Exercise the shipped pack through actual browser interactions at the authored horizon.
Timing: from accepted learner click handler to completed UI render, no automation overhead.
Cached path must make no engine download or search. Unknown position fallback separately tested."""
import functools,http.server,threading,json,statistics
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];traces=json.loads((D/"chapter3-training-traces.json").read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
timings=[];frames=[]
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch()
  for i,t in enumerate(traces):
   p=browser.new_page(viewport={"width":390,"height":844} if i%2 else {"width":1440,"height":1000});req=[];err=[]
   p.on("request",lambda r:req.append(r.url));p.on("pageerror",lambda e:err.append(str(e)))
   p.goto(url+"middlegame-pilot.html?example="+t["id"]);p.wait_for_function("document.querySelectorAll('#board button').length===64")
   p.locator("#depth").select_option(str(t["depth"]));p.locator("#limit").select_option(str(t["limit"]));p.locator("#mode").select_option("exam" if i%2 else "practice");p.locator("#opposition").select_option(t["opposition"]);p.locator("#start").click()
   p.wait_for_function("document.querySelector('#turn').textContent.startsWith('Your turn')")
   p.wait_for_function("document.querySelector(\'#board\').dataset.packReady===\'ready\'")
   for j,r in enumerate(t["records"]):
    u=r["uci"];assert p.locator("#board").get_attribute("data-fen")==r["root"]
    p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
    p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000)
    assert p.locator("#board").get_attribute("data-fen")==r["after"],(t["id"],j,p.locator("#status").inner_text())
    assert p.locator("#board").get_attribute("data-last-cached")=="true",(t["id"],j)
    timings.append(float(p.locator("#board").get_attribute("data-last-action-ms")))
    p.evaluate("new Promise(r=>requestAnimationFrame(()=>r()))");frames.append(float(p.locator("#board").get_attribute("data-last-frame-ms")))
    if i%2 and j+1<len(t["records"]):assert p.locator("#feedback").inner_text()==""
   assert p.locator("#turn").inner_text()=="Session finished"
   assert not any("stockfish" in r or ".wasm" in r for r in req),(t["id"],req)
   p.locator("#replay").click();assert p.locator("#board").get_attribute("data-fen")==t["root"]
   b=chess.Board(t["root"])
   for u in t["moves"]:
    b.push_uci(u);p.locator("#next-ply").click()
    assert p.locator("#board").get_attribute("data-fen")==b.fen()
   assert not err and p.evaluate("document.documentElement.scrollWidth<=innerWidth"),err
   p.close()
  # Unknown depth and legal deviation: no cached result at depth 18, actual worker.
  p=browser.new_page(viewport={"width":390,"height":844});p.goto(url+"middlegame-pilot.html?example="+traces[0]["id"]);p.wait_for_function("document.querySelectorAll('#board button').length===64")
  p.locator("#depth").select_option("18");p.locator("#limit").select_option("2");p.locator("#start").click()
  b=chess.Board(p.locator("#board").get_attribute("data-fen"));u=next(m.uci() for m in b.legal_moves if m.uci()!=traces[0]["records"][0]["uci"])
  p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click();p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000)
  assert p.locator("#board").get_attribute("data-last-cached")=="false" and "Decision not recorded" not in p.locator("#status").inner_text()
  print("UNCACHED_ACTION_MS",p.locator("#board").get_attribute("data-last-action-ms"),flush=True)
  browser.close()
q=sorted(timings)
print("FULL_CACHE_UI",len(traces),len(q),"median",round(statistics.median(q),1),"p95",round(q[int(.95*(len(q)-1))],1),"max",round(max(q),1),"under100",sum(x<100 for x in q),flush=True)
print("CACHE_NEXT_FRAME",len(frames),"median",round(statistics.median(frames),1),"max",round(max(frames),1),flush=True)
assert max(q)<100,("cached interaction target not met",max(q))
