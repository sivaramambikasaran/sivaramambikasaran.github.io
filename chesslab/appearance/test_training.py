"""Shared training controls: all board routes, exact line auto-next, Black orientation."""
import functools,http.server,threading,json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=sys.argv[1] if len(sys.argv)>1 else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();ctx=browser.new_context(viewport={"width":1440,"height":900});ctx.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
  routes=["v02/","kpkp/","legacy.html","classics/capablanca/","classics/capablanca/chapter2.html","classics/capablanca/chapter3.html","classics/capablanca/practice.html","classics/capablanca/practice2.html","classics/capablanca/recall.html","classics/capablanca/recall2.html","classics/capablanca/recall3.html","classics/capablanca/assessment.html","classics/capablanca/middlegame-pilot.html","openings/studio.html?manual=1","openings/drill.html"]
  for route in routes:
   p=ctx.new_page();err=[];p.on("pageerror",lambda e:err.append(str(e)));p.goto(base+route)
   p.wait_for_function("document.querySelectorAll('#board button').length===64")
   assert p.locator(".monk-toggle").count()==1,route
   assert p.locator(".monk-toggle").is_visible(),route
   # Exercise state is invariant across the presentation toggle.
   before=p.locator("#board").evaluate("(b)=>[...b.children].map(x=>x.getAttribute('aria-label'))")
   p.locator(".monk-toggle").click()
   assert p.locator("#board").is_visible() and p.locator(".monk-exit").is_visible(),route
   assert not p.locator(".cl-training-layout > :not(.cl-training-board)").first.is_visible(),route
   p.keyboard.press("Escape")
   assert p.locator(".monk-toggle").is_visible() and not p.locator(".monk-exit").is_visible(),route
   assert p.locator("#board").evaluate("(b)=>[...b.children].map(x=>x.getAttribute('aria-label'))")==before,route
   assert not err,(route,err)
   p.close()
  p=ctx.new_page();p.goto(base+"openings/studio.html?manual=1&color=black&root=start")
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert p.locator("#board button").first.get_attribute("data-square")=="h1"
  assert p.locator("#board button").last.get_attribute("data-square")=="a8"
  assert p.locator("#repertoire-side").inner_text()=="Building for Black"
  p.locator("#color").select_option("white")
  assert p.locator("#board button").first.get_attribute("data-square")=="a8"
  p.locator("#color").select_option("black")
  # Flipped click targets still execute the actual square move.
  p.locator('#board [data-square="e2"]').click();p.locator('#board [data-square="e4"]').click()
  assert p.locator("#history").text_content().strip()=="1. e4"
  p.goto(base+"openings/drill.html?color=black&root=start")
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert p.locator("#board button").first.get_attribute("data-square")=="h1" and p.locator("#drill-side").inner_text()=="Training as Black"
  p.evaluate("""()=>{localStorage.setItem('chesslab-repertoire-courses-v1',JSON.stringify({schema:1,courses:[{id:'qa',name:'Black QA',color:'black',chapters:[{id:'ch',name:'One',sections:[{id:'sec',name:'Main',variations:[{id:'v1',name:'First',path:['e2e4','e7e5']},{id:'v2',name:'Second',path:['d2d4','d7d5']},{id:'v3',name:'Third',path:['c2c4','e7e5']}]}]}]}]}))}""")
  p.goto(base+"openings/drill.html?course=qa&variation=v1&mode=exam")
  p.locator(".cl-auto-next input").check();p.locator("#drill-start").click();p.wait_for_function("document.querySelector('#drill-status').textContent==='Your move.'")
  p.locator(".monk-toggle").click()
  p.locator('#board [data-square="e7"]').click();p.locator('#board [data-square="e5"]').click()
  p.wait_for_function("new URLSearchParams(location.search).get('variation')==='v2' && document.querySelector('#drill-status').textContent==='Your move.'")
  assert p.locator(".monk-exit").is_visible()
  p.locator(".cl-auto-next input").uncheck()
  p.locator('#board [data-square="d7"]').click();p.locator('#board [data-square="d5"]').click()
  p.wait_for_function("document.querySelector('#drill-turn').textContent==='Drill complete'")
  p.locator(".cl-next-item").click()
  p.wait_for_function("new URLSearchParams(location.search).get('variation')==='v3' && document.querySelector('#drill-status').textContent==='Your move.'")
  p.locator('#board [data-square="e7"]').click();p.locator('#board [data-square="e5"]').click()
  p.wait_for_function("document.querySelector('#drill-turn').textContent==='Drill complete'")
  assert p.locator(".cl-next-item").is_disabled()
  attempts=p.evaluate("JSON.parse(localStorage.getItem('chesslab-opening-drill-v1')).filter(x=>x.courseId==='qa')")
  assert [a["variationId"] for a in attempts]==["v1","v2","v3"] and all(a["success"] for a in attempts)
  p.keyboard.press("Escape")
  # Explicit skip while active must not invoke a confirmation or create a solve.
  p.goto(base+"openings/drill.html?course=qa&variation=v1&mode=exam")
  prompts=[];p.on("dialog",lambda d:(prompts.append(d.message),d.dismiss()))
  p.locator("#drill-start").click();p.wait_for_function("document.querySelector('#drill-status').textContent==='Your move.'")
  p.locator(".cl-skip-item").click()
  p.wait_for_function("new URLSearchParams(location.search).get('variation')==='v2' && document.querySelector('#drill-status').textContent==='Your move.'")
  assert not prompts and p.evaluate("JSON.parse(localStorage.getItem('chesslab-opening-drill-v1')).filter(x=>x.courseId==='qa').length")==3
  # Real KPK completion and explicit skip, including saved attempt before advance.
  p.goto(base+"v02/");p.wait_for_function("document.querySelectorAll('#board button').length===64")
  first=p.evaluate("p.id")
  p.locator(".cl-auto-next input").check()
  p.evaluate("()=>{for(let i=0;i<220&&!ended;i++)move(C.best(s,T));if(!ended)throw Error('KPK did not complete')}")
  p.wait_for_function("(old)=>p.id!==old && !ended",arg=first)
  assert p.evaluate("(old)=>store.reviews[old]?.success===true",first)
  p.locator(".cl-auto-next input").uncheck();second=p.evaluate("p.id")
  p.locator(".cl-skip-item").click();p.wait_for_function("(old)=>p.id!==old",arg=second)
  assert p.evaluate("(old)=>store.reviews[old]?.success===false",second) and not prompts
  # KPKP reference play uses the shipped audited cache, not external lookups.
  p.route("https://tablebase.lichess.ovh/**",lambda r:r.abort())
  p.goto(base+"kpkp/");p.wait_for_function("positions.length>0 && !!choices && !busy",timeout=30000)
  first=p.evaluate("p.id");p.locator(".cl-auto-next input").check()
  p.evaluate("""async old=>{for(let i=0;i<500&&p.id===old&&!ended;i++){const m=choices?.[0]?.m;if(!m)throw Error('Missing cached choice');submit(m);while(busy&&p.id===old)await new Promise(r=>setTimeout(r,0));if(p.id===old&&retryAction)throw Error('Unexpected uncached lookup')}if(p.id===old&&!ended)throw Error('KPKP did not complete')}""",first)
  p.wait_for_function("(old)=>p.id!==old && !busy && !!choices",arg=first)
  assert p.evaluate("(old)=>store.reviews[old]?.success===true",first)
  p.locator(".cl-auto-next input").uncheck()
  p.goto(base+"classics/capablanca/chapter3.html")
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  p.locator(".cl-auto-next input").check();old=p.locator("#variation").input_value();p.locator("#end").click()
  p.wait_for_function("document.querySelector('#variation').value!=='"+old+"'")
  p.locator(".cl-auto-next input").uncheck()
  p.set_viewport_size({"width":375,"height":812});p.goto(base+"v02/");p.wait_for_function("document.querySelectorAll('#board button').length===64");p.locator(".monk-toggle").click()
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  assert p.locator("#board").bounding_box()["width"]>=300
  browser.close()
print("SHARED_TRAINING_PASS 15 routes; Black orientation; auto/manual next; explicit skip; KPK and KPKP completion; exact examination history; historical replay; mobile",flush=True)
