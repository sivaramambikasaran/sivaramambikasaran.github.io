"""Exercise shared piece input on every interactive route, both click and drag.
Use actual legal moves and course-owned grading. Read-only study stays read-only."""
import functools,http.server,threading,json,os
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BROWSER=os.getenv("CHESSLAB_INPUT_BROWSER","chromium")
PUBLIC=os.getenv("CHESSLAB_INPUT_PUBLIC")
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
routes=["openings/studio.html?draft=1&root=start&manual=1","learning/line.html?chapter=1&phase=learn","learning/flashcards.html?chapter=1","v02/?phase=train","kpkp/?phase=train","legacy.html","classics/capablanca/practice.html","classics/capablanca/practice2.html","classics/capablanca/recall.html","classics/capablanca/recall2.html","classics/capablanca/recall3.html","classics/capablanca/assessment.html","classics/capablanca/middlegame-pilot.html?example=CF1921-III-17-43"]
def box(p,s):
 b=p.locator('#board [data-square="'+s+'"]').bounding_box()
 assert b,s
 return b["x"]+b["width"]/2,b["y"]+b["height"]/2
def snapshot(p):
 return p.evaluate("()=>[document.querySelector('#board').dataset.fen||'',...[...document.querySelectorAll('#board button')].map(b=>b.getAttribute('aria-label'))]")
def move(p,u,drag):
 a,b=u[:2],u[2:4]
 p.locator("#board").scroll_into_view_if_needed()
 if drag:
  x,y=box(p,a);X,Y=box(p,b)
  p.mouse.move(x,y);p.mouse.down();p.mouse.move(X,Y,steps=7)
  assert p.locator(".cl-drag-piece").count()==1,(p.url,u)
  ghost=p.locator(".cl-drag-piece").bounding_box()
  assert abs(ghost["x"]+ghost["width"]/2-X)<3 and abs(ghost["y"]+ghost["height"]/2-Y)<3,(p.url,u,ghost)
  p.mouse.up()
  assert p.locator(".cl-drag-piece").count()==0
 else:
  p.locator('#board [data-square="'+a+'"]').click();p.locator('#board [data-square="'+b+'"]').click()
 if len(u)==5:
  choice=p.locator('[data-promo="'+u[4]+'" i]')
  if choice.count() and choice.first.is_visible():choice.first.click()
  else:
   p.locator("#piece").select_option(u[4]);p.locator("#promote").click()
def next_move(p,route):
 if route.startswith("openings/"):return "e2e4"
 if route.startswith("learning/"):
  if "flashcards" in route:p.locator("#hint").click();p.locator("#hint").click()
  arrow=p.locator(".learning-arrow");arrow.wait_for(state="visible")
  return "".join(arrow.get_attribute("data-"+k) or "" for k in ("from","to","promotion"))
 if route.startswith("v02/"):
  return p.evaluate("()=>{const m=C.best(s,T);return C.square(displaySquare(m.f))+C.square(displaySquare(m.to))+(m.promo||'').toLowerCase()}")
 if route.startswith("kpkp/"):
  p.wait_for_function("!!choices&&!busy")
  return p.evaluate("choices.find(m=>m.v===p.objective).uci")
 if route=="legacy.html":
  return p.evaluate("()=>{const m=p().moves.find(good);return sq(m.f)+sq(m.to)}")
 fen=p.locator("#board").get_attribute("data-fen")
 b=chess.Board(fen)
 if "/recall" in route:
  chapter=3 if "recall3" in route else 2 if "recall2" in route else 1
  rid=p.locator("#example").input_value()
  records=json.loads((ROOT/"classics/capablanca"/("chapter%d.json"%chapter)).read_text())["records"]
  rec=next(r for r in records if r["id"]==rid)
  g=chess.Board(rec["fen"])
  for san in rec["line"]:
   m=g.parse_san(san)
   if g.fen().split()[:4]==b.fen().split()[:4]:return m.uci()
   g.push(m)
  raise AssertionError((rid,fen))
 # Modern exact-result pages: use examination to check the same legal submission
 # without rejecting a theoretical deviation before the existing move handler.
 return next(m.uci() for m in b.legal_moves if not m.promotion)
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel="chrome") if BROWSER=="chrome" else getattr(pw,BROWSER).launch()
  for drag in (False,True):
   for route in routes:
    ctx=browser.new_context(viewport={"width":390 if drag else 1440,"height":844 if drag else 900})
    ctx.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
    p=ctx.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
    p.goto(base+route)
    p.wait_for_function("document.querySelector('#board')?.dataset.clDrag==='ready' && document.querySelectorAll('#board button').length===64",timeout=90000)
    if "/practice" in route:
     p.locator("#mode").select_option("exam");p.locator("#start").click()
    p.wait_for_function("document.querySelectorAll('#board button:not(:disabled)').length>0",timeout=90000)
    u=next_move(p,route);before=snapshot(p)
    if drag:
     # Dropping back onto the source must not submit a move.
     p.locator("#board").scroll_into_view_if_needed();x,y=box(p,u[:2]);p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+8,y,steps=3);p.mouse.move(x,y);p.mouse.up()
     assert snapshot(p)==before and p.locator(".cl-drag-piece").count()==0,route
    move(p,u,drag)
    p.wait_for_function("(before)=>JSON.stringify([document.querySelector('#board').dataset.fen||'',...[...document.querySelectorAll('#board button')].map(b=>b.getAttribute('aria-label'))])!==JSON.stringify(before)",arg=before,timeout=90000)
    assert not errors,(route,errors)
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),route
    print("BOARD_INPUT_ROUTE_PASS",BROWSER,"drag" if drag else "click",route,u,flush=True)
    ctx.close()
  for route in ("classics/capablanca/","classics/capablanca/chapter2.html","classics/capablanca/chapter3.html"):
   p=browser.new_page();p.goto(base+route);p.wait_for_function("document.querySelectorAll('#board button').length===64")
   assert p.locator("#board button:disabled").count()==64 and p.locator("#board").get_attribute("data-cl-drag") is None
   p.close()
  # Creator defaults: automatic hybrid analysis, sole Masters database, manual replies.
  p=browser.new_page();p.goto(base+"openings/studio.html?draft=1&root=start&manual=1")
  p.wait_for_function("document.querySelector('#board')?.dataset.clDrag==='ready'")
  assert p.locator("#analysis-mode").input_value()=="hybrid"
  assert p.locator("#auto-analyse").is_checked() and not p.locator("#auto").is_checked()
  assert p.locator("input[id^=db-]:checked").evaluate_all("(a)=>a.map(x=>x.id)")==["db-masters"]
  p.close()
  if BROWSER in ("chrome","chromium"):
   # A real Chromium touch pointer (not a simulated mouse at mobile width).
   ctx=browser.new_context(viewport={"width":390,"height":844},has_touch=True,is_mobile=True)
   p=ctx.new_page();p.goto(base+"openings/studio.html?draft=1&root=start&manual=1")
   p.wait_for_function("document.querySelector(\'#board\')?.dataset.clDrag===\'ready\'")
   p.locator("#board").scroll_into_view_if_needed();x,y=box(p,"e2");X,Y=box(p,"e4")
   cdp=ctx.new_cdp_session(p)
   def touch(kind,x=0,y=0):cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":[{"x":x,"y":y,"id":1}] if kind in ("touchStart","touchMove") else []})
   before=snapshot(p);touch("touchStart",x,y);touch("touchMove",x+12,y);p.wait_for_selector(".cl-drag-piece");touch("touchCancel");assert snapshot(p)==before and p.locator(".cl-drag-piece").count()==0
   touch("touchStart",x,y);touch("touchMove",X,Y);p.wait_for_selector(".cl-drag-piece");touch("touchEnd");p.wait_for_function("document.querySelector(\'#history\')?.textContent.includes(\'e4\')")
   assert p.locator(".cl-drag-piece").count()==0
   print("TOUCH_POINTER_PASS",BROWSER,flush=True);ctx.close()
  browser.close()
print("ALL_INTERACTIVE_BOARD_INPUT_PASS",BROWSER,len(routes),2,flush=True)
