"""Audit each published ChessLab HTML route; source template is not a user page."""
import functools,http.server,threading,os,re,time,urllib.request
from pathlib import Path
from urllib.parse import urljoin,urlparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=os.getenv("CHESSLAB_NAV_PUBLIC")
BROWSER=os.getenv("CHESSLAB_NAV_BROWSER","chromium")
pages=sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*.html") if "src" not in p.relative_to(ROOT).parts and str(p.relative_to(ROOT))!="openings/drill.html")
assert pages and "index.html" in pages and "openings/index.html" in pages,pages
params={"openings/course.html":"?course=white","openings/studio.html":"?draft=1&root=start&manual=1","learning/line.html":"?chapter=1&phase=learn","learning/flashcards.html":"?chapter=1"}
# Assert all public HTML and shared appearance resources match the candidate.
if PUBLIC:
 base=PUBLIC.rstrip("/")+"/"
 files=pages+["openings/drill.html","appearance/theme.js","appearance/theme.css","openings/course.mjs","catalogue.css","catalogue.js","openings/library.css","openings/library.mjs","openings/courses.css","classics/capablanca/course.css","learning/dashboard.css","learning/dashboard.mjs","learning/progress.js","learning/line-items.mjs","learning/flashcard-items.mjs","course-index.json","kpk-curation.js"]
 deadline=time.monotonic()+600
 while True:
  try:
   for path in files:
    with urllib.request.urlopen(base+path+"?audit="+str(time.time_ns()),timeout=20) as res:assert res.read()==(ROOT/path).read_bytes(),path
   break
  except Exception:
   if time.monotonic()>=deadline:raise
   time.sleep(10)
 print("NAVIGATION_PUBLIC_ASSETS_PASS",len(files),flush=True)
out=ROOT/"navigation-audit";out.mkdir(exist_ok=True)
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel="chrome") if BROWSER=="chrome" else getattr(pw,BROWSER).launch()
  overflow=[]
  for width,height in [(1440,900),(375,812)]:
   ctx=browser.new_context(viewport={"width":width,"height":height})
   ctx.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
   p=ctx.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
   for path in pages:
    errors.clear()
    url=base+path+params.get(path,"")
    response=p.goto(url,wait_until="domcontentloaded")
    assert response and response.ok,(path,response.status if response else None)
    nav=p.locator(".cl-global-header");nav.wait_for(state="visible")
    assert nav.count()==1 and p.locator(".cl-appearance-trigger").count()==1,path
    assert nav.locator(".cl-global-brand").inner_text()=="ChessLab",path
    assert nav.locator("nav a").all_inner_texts()==["Courses","Opening repertoire","Create variation"],path
    assert nav.locator("nav a[aria-current=page]").count()==1,path
    assert nav.locator("nav a").evaluate_all("(els)=>els.map(e=>e.href)")==[base+"#courses",base+"openings/",base+"openings/studio.html?draft=1&root=start&manual=1"],path
    assert nav.locator(".cl-appearance-trigger").inner_text()=="Appearance",path
    assert p.title().strip() and p.locator("h1").count()>=1,path
    assert not p.locator("main header .cl-product-nav").count(),path
    assert not p.locator("a[href*='drill.html']").count(),path
    p.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
    wide=p.evaluate("document.documentElement.scrollWidth>innerWidth")
    if wide:
     evidence=p.evaluate("""()=>({viewport:[innerWidth,document.documentElement.clientWidth,document.documentElement.scrollWidth,visualViewport?.width],overflow:[...document.querySelectorAll('body,body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.right>innerWidth+1||e.scrollWidth>e.clientWidth+2)}).slice(0,30).map(e=>({tag:e.tagName,id:e.id,cls:String(e.className),right:Math.round(e.getBoundingClientRect().right),w:e.clientWidth,sw:e.scrollWidth,overflow:getComputedStyle(e).overflowX}))})""")
     overflow.append((path,width,evidence))
     print("NAV_PAGE_OVERFLOW",BROWSER,width,path,evidence,flush=True)
    assert nav.evaluate("(n)=>getComputedStyle(n).position")== "sticky",path
    assert nav.locator(".cl-global-inner").evaluate("(n)=>parseFloat(getComputedStyle(n).paddingTop)") >= (7 if width<760 else 8),path
    assert nav.locator(".cl-global-nav").evaluate("(n)=>parseFloat(getComputedStyle(n).columnGap)") >= (5 if width<760 else 12),path
    p.evaluate("window.scrollTo(0,120)")
    p.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
    assert abs(nav.evaluate("(n)=>n.getBoundingClientRect().top"))<=1,path
    p.evaluate("window.scrollTo(0,0)")
    assert nav.evaluate("(n)=>n.getBoundingClientRect().height")<=(84 if width<760 else 54),path
    for label in ("Courses","Opening repertoire","Create variation"):
     assert nav.get_by_role("link",name=label,exact=True).is_visible(),(path,label)
    if path=="openings/index.html":
     p.wait_for_function("document.querySelectorAll('.repertoire-card').length===2 && document.querySelectorAll('.opening-card').length===31")
     assert p.locator("#inbox-count").inner_text()=="0"
     assert p.locator(".repertoire-card[data-side=white]").count()==1 and p.locator(".repertoire-card[data-side=black]").count()==1
     assert p.locator(".repertoire-card .repertoire-stat").count()==4
     assert p.locator(".repertoire-card .repertoire-icon img").evaluate_all("(a)=>a.every(e=>e.alt==='')")
     assert p.locator(".library-toolbar .button").count()==2
     for selector in (".library-toolbar>a", "#create-course"):
      b=p.locator(selector).bounding_box()
      assert b and 36<=b["height"]<=48 and b["width"]<250,(width,selector,b)
     assert p.locator(".opening-filter-bar #opening-search").is_visible()
     assert p.locator(".opening-filter-bar #opening-side").is_visible()
     assert p.locator(".opening-filter-bar #opening-course").is_visible()
     if width>=1000:
      heading=p.locator("#my-title").bounding_box(); toolbar=p.locator(".library-toolbar").bounding_box()
      assert heading and toolbar and abs(heading["y"]-toolbar["y"])<35,(heading,toolbar)
      a,b=p.locator(".repertoire-card").evaluate_all("(a)=>a.map(e=>({y:e.getBoundingClientRect().y,h:e.getBoundingClientRect().height}))")
      assert abs(a["y"]-b["y"])<1 and abs(a["h"]-b["h"])<1,(a,b)
     print("PROFESSIONAL_REPERTOIRE_LIBRARY_PASS",BROWSER,width,flush=True)
    if path=="index.html":
     p.wait_for_function("document.querySelectorAll('.course-card').length===5")
     assert p.locator("#catalogue-heading").inner_text()=="Courses and books"
     assert p.locator(".course-card[data-status=classic]").count()==1
     assert p.locator(".course-card[data-status=planned]").count()==2
     assert p.locator(".course-card[data-status=planned] a").count()==0
     assert p.locator(".course-card[data-status=planned]").evaluate_all("(a)=>a.every(e=>getComputedStyle(e).borderTopStyle==='dashed')")
     if width>=1000:
      classic=p.locator(".course-card[data-status=classic]").bounding_box()
      regular=p.locator(".course-card[data-status=available]").first.bounding_box()
      assert classic["width"]>regular["width"]*1.8,(classic,regular)
     print("PROFESSIONAL_COURSE_CATALOGUE_PASS",BROWSER,width,flush=True)
    if path=="classics/capablanca/course.html":
     assert p.locator(".book-cover").is_visible()
     assert p.locator(".book-home .chapter").count()==3
     assert p.locator(".book-home .chapter-actions a").count()==9
     print("PROFESSIONAL_BOOK_HOME_PASS",BROWSER,width,flush=True)
    if path=="openings/course.html":
     p.wait_for_function("document.querySelector('#course-name').textContent.length>0")
     assert p.locator(".repertoire-course-intro #course-name").is_visible()
     assert p.locator("#repertoire-chapters-title").is_visible()
     assert p.locator("#learning-actions a").count()==3
     assert p.locator("#management").is_hidden()
     print("PROFESSIONAL_REPERTOIRE_COURSE_PASS",BROWSER,width,flush=True)
    if path=="learning/dashboard.html":
     p.wait_for_function("document.querySelector('#dashboard-status').textContent.includes('Progress loaded')")
     assert p.locator("#dashboard-books .dashboard-card").count()==3
     assert p.locator("#dashboard-repertoires .dashboard-card").count()==2
     assert p.locator("#dashboard-endgames .dashboard-card").count()==2
     assert p.locator("#dashboard-overview .dashboard-metric strong").all_inner_texts()==["0","0","0","0"]
     assert p.locator("#dashboard-endgames [data-scope=kpk]").inner_text().find("204 main training positions")>=0
     assert p.locator("#dashboard-endgames [data-scope=kpkp]").inner_text().find("255 main training positions")>=0
     assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
     print("DASHBOARD_FRESH_LAYOUT_PASS",BROWSER,width,flush=True)
    if path=="openings/studio.html":
     p.wait_for_function("document.querySelectorAll('#board button').length===64")
     assert p.locator("#course-assign").is_visible()
     assert p.locator("#auto-analyse").is_checked() and not p.locator("#auto").is_checked()
     assert p.locator("#analysis-mode").input_value()=="hybrid"
     board=p.locator("#board").bounding_box()
     assert board and abs(board["width"]-board["height"])<=1,(path,board)
     if width>=1000:
      assert board["y"]+board["height"]<=height+1,(path,board)
      assert p.locator("#workspace-board").evaluate("(e)=>getComputedStyle(e).overflowY")=="visible"
      assert p.locator("#workspace-variation").bounding_box()["x"]>board["x"]
      e=p.locator(".studio-engine-empty:visible, #recommendations > [data-source=engine]:visible").bounding_box();m=p.locator(".studio-masters-empty:visible, #recommendations > [data-source=masters]:visible").bounding_box()
      assert e and m and e["y"]+e["height"]<=m["y"]+1 and m["y"]+m["height"]<=height+1,(e,m)
      assert p.locator("#workspace-tools").evaluate("(e)=>getComputedStyle(e).overflowY")=="visible"
     print("STUDIO_WORKSPACE_NAV_PASS",BROWSER,width,flush=True)
    assert not errors,(path,errors)
    p.screenshot(path=str(out/(path.replace("/","_")+"-"+str(width)+".png")))
    print("NAV_PAGE_CHECKED_WITH_OVERFLOW" if wide else "NAV_PAGE_PASS",BROWSER,width,path,p.title(),flush=True)
   # Compatibility redirect is not an interactive page and must not mutate data.
   p.goto(base+"openings/drill.html?course=white&mode=exam");p.wait_for_url("**/course.html?course=white")
   p.wait_for_function("document.querySelectorAll('#learning-actions a').length===3")
   assert not p.locator("#drill-start").count()
   # Actual navigation from the main page AND opening catalogue.
   for start in ["","openings/"]:
    p.goto(base+start)
    p.locator(".cl-global-nav").get_by_role("link",name="Create variation",exact=True).click()
    p.wait_for_url("**/openings/studio.html?draft=1&root=start&manual=1")
    p.wait_for_function("document.querySelectorAll('#board button').length===64")
    assert p.locator("#course-save").is_visible()
    p.locator(".cl-global-nav").get_by_role("link",name="Opening repertoire",exact=True).click()
    p.wait_for_url("**/openings/")
    p.locator(".cl-global-nav").get_by_role("link",name="Courses",exact=True).click()
    p.wait_for_url("**/#courses")
   # Training keeps the global bar out of Monk Mode; returning restores it.
   p.goto(base+"learning/line.html?chapter=1&phase=learn")
   p.wait_for_function("document.querySelectorAll('#board button').length===64")
   p.locator(".monk-toggle").click()
   assert p.locator(".cl-global-header").is_hidden() and p.locator("#board").is_visible()
   p.keyboard.press("Escape");assert p.locator(".cl-global-header").is_visible()
   ctx.close()
  browser.close()
assert not overflow,overflow
print("NAVIGATION_ALL_PAGES_PASS",BROWSER,len(pages),2,flush=True)
