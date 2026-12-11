"""Browser regression for real one-move flashcard sessions."""
import functools,http.server,threading,os,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=os.getenv("CHESSLAB_FLASHCARD_PUBLIC")
if PUBLIC:
 base=PUBLIC.rstrip("/")+"/"
 paths=["learning/flashcards.html","learning/flashcards.mjs","learning/flashcards.css","learning/flashcard-items.mjs","learning/line-items.mjs","classics/capablanca/course.html","openings/course.html","openings/course.mjs"]
 deadline=time.monotonic()+600
 while True:
  try:
   for path in paths:
    with urllib.request.urlopen(base+path+"?audit="+str(time.time_ns()),timeout=20) as response:assert response.read()==(ROOT/path).read_bytes(),path
   break
  except Exception:
   if time.monotonic()>=deadline:raise
   time.sleep(10)
 print("FLASHCARD_PUBLIC_ASSETS_PASS",len(paths),flush=True)
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":375,"height":812});errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto(base+"classics/capablanca/course.html")
  for n in (1,2,3):
   ch=p.locator(f'[data-chapter="{n}"]')
   assert ch.locator("details").count()==0
   assert ch.locator(".chapter-actions a").all_inner_texts()==["Learn","Train","Flashcards"]
  p.locator('[data-chapter="1"]').get_by_role("link",name="Flashcards").click()
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert p.locator("#answer").is_hidden() and p.locator(".learning-arrow").count()==0
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  p.evaluate("""()=>{localStorage.setItem('chesslab-repertoire-courses-v1',JSON.stringify({schema:1,courses:[{id:'fc',name:'White QA',color:'white',chapters:[{id:'ch',name:'Main',sections:[{id:'s',name:'Lines',variations:[{id:'a',name:'A',path:['g1f3','g8f6','g2g3','g7g6','f1g2']},{id:'b',name:'B',path:['g2g3','g7g6','g1f3','g8f6','d2d4']}]}]}]},{id:'blackfc',name:'Black QA',color:'black',chapters:[{id:'bc',name:'Main',sections:[{id:'bs',name:'Lines',variations:[{id:'bv',name:'Black line',path:['e2e4','e7e5','g1f3','b8c6']}]}]}]}]}));localStorage.setItem('chesslab-auto-next-v1','no')}""")
  p.goto(base+"openings/course.html?course=fc")
  p.locator("#learning-actions").get_by_role("link",name="Flashcards").click()
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert "0/4 this round" in p.locator("#summary").inner_text()
  assert p.locator("#board button").first.get_attribute("data-square")=="a8"
  # Independent fixture reconstructs valid answers from saved paths.
  deck=p.evaluate("""async()=>{const {Chess}=await import('../openings/vendor/chess.mjs');const m={};for(const path of [['g1f3','g8f6','g2g3','g7g6','f1g2'],['g2g3','g7g6','g1f3','g8f6','d2d4']]){const g=new Chess();for(const u of path){if(g.turn()==='w'){const k=g.fen().split(' ').slice(0,4).join(' ');(m[k]??=[]).push(u)}g.move({from:u.slice(0,2),to:u.slice(2,4)})}}return m}""")
  seen=set()
  for i in range(4):
   fen=p.locator("#board").get_attribute("data-fen");key=" ".join(fen.split()[:4]);assert key not in seen and key in deck;seen.add(key)
   assert p.locator("#answer").is_hidden() and p.locator(".learning-arrow").count()==0
   u=deck[key][-1]
   if i==0:
    p.locator("#hint").click();assert p.locator(".hint-source").count()==1 and p.locator(".learning-arrow").count()==0
    p.locator("#hint").click();assert p.locator(".learning-arrow").count()==1
    assert p.locator("#board").get_attribute("data-fen")==fen
   p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
   assert p.locator("#status").inner_text().startswith("Correct")
   assert p.locator("#answer").is_visible() and p.locator(".learning-arrow").count()==0
   assert p.locator("#board").get_attribute("data-fen").split()[1]=="b"
   if i<3:p.get_by_role("button",name="Next card",exact=True).click()
  assert len(seen)==4 and "3 first-pass correct" in p.locator("#summary").inner_text()
  assert p.evaluate("localStorage.getItem('chesslab-learning-v1')")==None
  p.reload();p.wait_for_function("document.querySelector('#summary')?.textContent.includes('3/4 latest unaided correct')")
  p.goto(base+"learning/flashcards.html?course=blackfc")
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  assert p.locator("#board button").first.get_attribute("data-square")=="h1"
  assert "Black to move" in p.locator("#status").inner_text()
  p.locator(".monk-toggle").click();p.locator("#hint").click();assert p.locator(".hint-source").is_visible()
  p.locator("#hint").click();assert p.locator(".learning-arrow").is_visible()
  p.keyboard.press("Escape");p.get_by_role("button",name="Skip card",exact=True).click()
  assert "1/2 this round" in p.locator("#summary").inner_text()
  p.goto(base+"learning/flashcards.html?course=fc&variation=a")
  p.wait_for_function("document.querySelector('#summary')?.textContent.includes('0/3 this round')")
  assert not errors,errors
  browser.close()
print("FLASHCARD_BROWSER_PASS",flush=True)
