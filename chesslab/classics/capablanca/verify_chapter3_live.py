"""Independent public release identity, navigation and cache-only training."""
import hashlib,json,time,pathlib,urllib.request
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path("chesslab");d="classics/capablanca/";base="https://sivaramambikasaran.github.io/chesslab/"
files=["index.html","catalogue.js"]+[d+x for x in ["course.html","legacy.html","course.css","course.js","chapter2.html","chapter3.html","chapter3.json","study3.mjs","recall3.html","recall3.mjs","middlegame-pilot.html","middlegame-pilot.mjs","middlegame-session.mjs","middlegame-goals.mjs","middlegame-cache.mjs","middlegame-policy.mjs","engine-assessment.mjs","chapter3-historical.pgn","chapter3-training-pack.json"]]
for attempt in range(12):
 try:
  for f in files:
   with urllib.request.urlopen(base+f+"?audit="+str(time.time_ns()),timeout=20) as r:assert r.read()==(root/f).read_bytes(),f
  break
 except Exception as e:
  if attempt==11:raise
  print("Waiting for exact release:",e,flush=True);time.sleep(10)
print("CHAPTER3_LIVE_ASSETS_PASS",len(files),flush=True)
trace=next(t for t in json.loads((root/d/"chapter3-training-traces.json").read_text()) if t["id"]=="CF1921-III-17-43" and t["depth"]==14 and t["opposition"]=="strongest")
with sync_playwright() as pw:
 browser=pw.chromium.launch();p=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True);req=[];err=[]
 p.on("request",lambda r:req.append(r.url));p.on("pageerror",lambda e:err.append(str(e)))
 p.goto(base);p.locator('[data-course="capablanca"]').get_by_role("link",name="Open course").click()
 p.wait_for_url("**/classics/capablanca/course.html")
 expect(p.locator('[data-chapter="3"] .chapter-actions a')).to_have_count(3,timeout=30000)
 assert p.locator('[data-chapter="3"] details').count()==0
 assert p.locator('[data-chapter="3"] .chapter-actions a').all_inner_texts()==["Learn","Train","Flashcards"]
 p.goto(base+d+"chapter3.html")
 p.wait_for_function("document.querySelectorAll('#board button').length===64")
 p.locator("#next").click();assert "1 /" in p.locator("#status").inner_text()
 p.locator("#engine-example").click();p.wait_for_function("document.querySelector('#board')?.dataset.packReady==='ready'")
 u=trace["records"][0]["uci"]
 p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
 p.wait_for_function("(fen)=>document.querySelector('#board')?.dataset.fen===fen",arg=trace["records"][0]["after"])
 assert p.locator("#board").get_attribute("data-fen")==trace["records"][0]["after"]
 assert p.locator("#board").get_attribute("data-last-cached")=="true"
 assert not any("stockfish" in r or ".wasm" in r for r in req) and not err,err
 assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
 print("CHAPTER3_LIVE_CACHED_ACTION_MS",p.locator("#board").get_attribute("data-last-action-ms"),flush=True)
 browser.close()
print("CHAPTER3_LIVE_BROWSER_PASS",flush=True)
