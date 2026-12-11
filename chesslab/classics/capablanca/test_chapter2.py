import json,sys,time,functools,http.server,threading
from pathlib import Path
import chess,chess.syzygy
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1];data=json.loads((D/"chapter2.json").read_text());pack=json.loads((D/"chapter2-facts.json").read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with chess.syzygy.open_tablebase(sys.argv[1]) as tb,http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();base=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch()
  for width,height in [(1440,1000),(390,844)]:
   page=browser.new_page(viewport={"width":width,"height":height});errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
   page.goto(base+"chapter2.html");page.wait_for_function("document.querySelectorAll('#board button').length===64")
   for s in data["sections"]:
    page.locator("#section").select_option(str(s["number"]))
    for i,r in enumerate(data["records"]):
     if r["section"]!=s["number"]:continue
     page.locator("#example").select_option(str(i))
     if r["line"]:
      page.locator("#end").click();assert page.locator("#status").inner_text().startswith(str(len(r["line"]))+" /")
      page.locator("#restart").click()
      for j in range(1,len(r["alternatives"])+1):
       page.locator("#variation").select_option(str(j));page.locator("#end").click()
     assert page.locator("#board button").count()==64
     assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(width,r["id"])
   assert not errors,errors;page.close()
  print("CHAPTER2_STUDY_BROWSER_PASS",flush=True)
  page=browser.new_page(viewport={"width":1440,"height":1000});remote=[];errors=[]
  page.on("pageerror",lambda e:errors.append(str(e)));page.route("https://tablebase.lichess.ovh/**",lambda route:(remote.append(route.request.url),route.abort()))
  page.goto(base+"practice2.html");page.wait_for_function("document.querySelectorAll('#board button').length===64")
  def wait():
   page.wait_for_function("['Your turn','Attempt finished','Exact lookup paused'].some(s=>document.querySelector('#turn').textContent.startsWith(s))")
   assert page.locator("#turn").inner_text()!="Exact lookup paused",page.locator("#status").inner_text()
  times=[]
  for mode in ("practice","exam"):
   for r in [x for x in data["records"] if x.get("exact")]:
    page.locator("#example").select_option(r["id"]);page.locator("#mode").select_option(mode);page.locator("#start").click()
    ref={};b=chess.Board(r["fen"])
    for u in pack["paths"][r["id"]]:ref[b.epd()]=u;b.push_uci(u)
    for count in range(100):
     wait()
     if page.locator("#turn").inner_text()=="Attempt finished":break
     b=chess.Board(page.locator("#board").get_attribute("data-fen"));assert b.turn and tb.probe_wdl(b)==2
     if b.epd() in ref:u=ref[b.epd()]
     else:
      assert len(b.piece_map())==3
      a=[]
      for m in b.legal_moves:
       b.push(m);w=tb.probe_wdl(b);dtz=tb.probe_dtz(b);b.pop()
       if w==-2:a.append((abs(dtz),m.uci()))
      u=min(a)[1]
     t=time.monotonic();page.locator('#board [data-square="'+u[:2]+'"]').click();page.locator('#board [data-square="'+u[2:4]+'"]').click();wait();times.append(round((time.monotonic()-t)*1000,1))
    assert "Objective achieved." in page.locator("#report").inner_text(),(r["id"],mode,page.locator("#status").inner_text())
    b=chess.Board(page.locator("#board").get_attribute("data-fen"));assert b.is_checkmate()
    page.locator("#review-line").click();assert page.locator("#board").get_attribute("data-fen")==r["fen"]
    print("CHAPTER2_TRAINING_PASS",r["id"],mode,count,flush=True)
  assert not remote and not errors,(remote,errors)
  print("CHAPTER2_ALL_EXACT_PASS",len(times),max(times),sum(x<100 for x in times),flush=True)
  browser.close()
