"""Real Stockfish top three, independent Masters fixture and painted hit testing."""
import functools,http.server,threading,os,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=os.getenv("CHESSLAB_NAV_PUBLIC")
BROWSER=os.getenv("CHESSLAB_NAV_BROWSER","chromium")
if PUBLIC:
 base=PUBLIC.rstrip("/")+"/";deadline=time.monotonic()+600
 assets=["openings/studio.html","openings/focus.css","openings/style.css","openings/app.mjs","openings/sources.mjs"]
 while True:
  try:
   for path in assets:
    with urllib.request.urlopen(base+path+"?audit="+str(time.time_ns()),timeout=20) as r:assert r.read()==(ROOT/path).read_bytes(),path
   break
  except Exception:
   if time.monotonic()>=deadline:raise
   time.sleep(10)
 print("STUDIO_PRIMARY_PUBLIC_ASSETS_PASS",len(assets),flush=True)
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
def metrics(page):
 return page.evaluate("""()=>{
 const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,w:r.width,h:r.height}};
 const result={board:rect(document.querySelector('#board')),viewport:innerHeight,sources:{}};
 for(const id of ['engine','masters']){
 const section=document.querySelector('#recommendations > [data-source='+id+']');
 result.sources[id]={box:rect(section),rows:[...section.querySelectorAll('article')].map(e=>{const b=e.querySelector('button'),r=b.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {uci:e.dataset.uci,box:rect(e),button:rect(b),hit:hit===b||b.contains(hit)}})};
 }return result
 }""")
def check(page,width,height):
 data=metrics(page)
 engine,masters=(data["sources"][x] for x in ("engine","masters"))
 assert len(engine["rows"])==len(masters["rows"])==3,data
 assert len({r["uci"] for r in engine["rows"]})==3,data
 assert engine["box"]["bottom"]<=masters["box"]["y"]+1,data
 for source in (engine,masters):
  prev=source["box"]["y"]
  for row in source["rows"]:
   assert row["box"]["y"]>=prev-1 and row["box"]["bottom"]<=source["box"]["bottom"]+1,data
   assert row["button"]["bottom"]<=row["box"]["bottom"]+1,data
   prev=row["box"]["bottom"]
 if width>=1000:
  assert masters["box"]["bottom"]<=height+1 and data["board"]["bottom"]<=height+1,data
  assert all(r["hit"] for s in (engine,masters) for r in s["rows"]),data
 else:
  for id in ("engine","masters"):
   for row in page.locator("#recommendations > [data-source="+id+"] article button").all():
    row.scroll_into_view_if_needed()
    assert row.evaluate("""b=>{const r=b.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return hit===b||b.contains(hit)}"""),data
  page.evaluate("scrollTo(0,0)")
 return data
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel="chrome") if BROWSER=="chrome" else getattr(pw,BROWSER).launch()
  for width,height in [(1440,900),(1024,768),(375,812)]:
   page=browser.new_page(viewport={"width":width,"height":height})
   page.route("https://explorer.lichess.ovh/**",lambda r:r.fulfill(json={"white":800000,"draws":600000,"black":600000,"moves":[{"uci":"e2e4","white":300000,"draws":250000,"black":240000},{"uci":"d2d4","white":220000,"draws":200000,"black":190000},{"uci":"g1f3","white":80000,"draws":70000,"black":60000}]},headers={"Access-Control-Allow-Origin":"*"}))
   page.goto(base+"openings/studio.html?draft=1&root=start&manual=1")
   page.wait_for_function("""()=>document.querySelectorAll('#recommendations > [data-source=engine] article').length===3 && document.querySelectorAll('#recommendations > [data-source=masters] article').length===3 && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('cross-evaluating')""",timeout=120000)
   page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
   before=check(page,width,height)
   assert page.locator("#auto-analyse").is_checked()
   # An actual click on engine rank 3 must choose that move, not a database row.
   third=page.locator("#recommendations > [data-source=engine] article").nth(2)
   u=third.get_attribute("data-uci")
   assert u and len(u)==4
   third.locator("button").click(timeout=5000)
   page.wait_for_function("document.querySelector('#turn').textContent.startsWith('Black to move')")
   assert page.locator("#board [data-square="+u[2:]+"] img").count()==1
   assert page.locator("#board [data-square="+u[:2]+"] img").count()==0
   if width>=1000:
    after=page.locator("#board").bounding_box()
    for k,kk in (("x","x"),("y","y"),("w","width"),("h","height")):assert abs(before["board"][k]-after[kk])<=1,(before,after)
   print("STUDIO_ALL_THREE_VISIBLE_AND_THIRD_CLICK_PASS",BROWSER,width,height,u,flush=True)
   page.close()
  browser.close()
