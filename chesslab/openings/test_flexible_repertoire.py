import functools,http.server,threading,os,time,urllib.request,urllib.error,re
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=os.getenv("CHESSLAB_FLEXIBLE_PUBLIC")
# The retired drill is a compatibility redirect, not an interactive module.
retired="openings/drill.mjs"
assert not (ROOT/retired).exists(),retired
if PUBLIC:
 base=PUBLIC.rstrip("/")+"/"
 files=["index.html","catalogue.js","openings/course.html","openings/course.mjs","openings/courses.css","openings/index.html","openings/library.mjs","openings/studio.html","openings/app.mjs","openings/repertoire-courses.mjs","openings/inbox.html","openings/inbox.mjs","openings/drill.html","learning/line-items.mjs","learning/flashcards.html","learning/flashcards.mjs","learning/flashcard-items.mjs","classics/capablanca/course.html"]
 deadline=time.monotonic()+600
 while True:
  try:
   for path in files:
    with urllib.request.urlopen(base+path+"?audit="+str(time.time_ns()),timeout=20) as response:assert response.read()==(ROOT/path).read_bytes(),path
   path=retired
   try:
    with urllib.request.urlopen(base+retired+"?audit="+str(time.time_ns()),timeout=20) as response:raise AssertionError((retired,response.status,"retired module still served"))
   except urllib.error.HTTPError as exc:
    assert exc.code in (404,410),(retired,exc.code)
   break
  except Exception as exc:
   if time.monotonic()>=deadline:raise AssertionError(("public asset audit failed",path)) from exc
   time.sleep(10)
 print("FLEXIBLE_PUBLIC_ASSETS_PASS",len(files),flush=True)
 print("RETIRED_DRILL_MODULE_ABSENT_PASS",flush=True)
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":375,"height":812});err=[];p.on("pageerror",lambda e:err.append(str(e)))
  p.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
  def enter_management():
   expect(p.locator("#manage-link")).to_have_attribute("href",re.compile(r"manage=1"),timeout=30000)
   p.locator("#manage-link").click()
   p.wait_for_url("**/course.html?*manage=1")
   expect(p.locator("#delete-course")).to_be_visible(timeout=30000)
  p.goto(base+"openings/course.html?course=white")
  expect(p.locator("#learning-actions a")).to_have_text(["Learn","Train","Flashcards"],timeout=30000)
  assert p.locator("details").count()==0
  assert p.locator("#management").is_hidden()
  enter_management()
  assert p.locator("#delete-course").is_visible()
  def settle_creator_analysis():
   # This lifecycle fixture deliberately blocks external Masters requests.
   # Wait for the actual default local Stockfish search to complete before
   # leaving/reloading the creator; otherwise WebKit can report an aborted
   # worker script load as a page error. Do not suppress any page errors.
   p.wait_for_function("document.querySelectorAll('#board button').length===64")
   assert p.locator("#auto-analyse").is_checked() and not p.locator("#auto").is_checked()
   assert p.locator("#analysis-mode").input_value()=="hybrid"
   p.wait_for_function("""()=>document.querySelectorAll('#recommendations [data-source=engine] article').length===3 && document.querySelector('#sources').textContent.includes('Engine: 3 moves') && !/loading|cross-evaluating/.test(document.querySelector('#sources').textContent)""",timeout=120000)
   assert p.locator("#recommendations [data-source=engine] article").first.is_visible()
   assert not err,err
  def save(name,u):
   settle_creator_analysis()
   p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:]}"]').click()
   settle_creator_analysis()
   p.locator("#course-save").click();p.locator("#save-name").fill(name)
   p.locator("#save-form button[type=submit]").click()
   p.wait_for_url("**/studio.html?**variation=**" if name!="Global" else "**/studio.html?unassigned=**")
   settle_creator_analysis()
  p.locator("#add-course-variation").click();save("Course","e2e4")
  p.locator("#course-return").click();enter_management()
  ch=p.locator('[data-chapter="white-main"]')
  ch.locator(".course-actions").get_by_role("link",name="Create variation").click();save("Chapter","d2d4")
  p.locator("#course-return").click();enter_management()
  p.locator('[data-section="white-general"]').get_by_role("link",name="Create variation").click();save("Section","g1f3")
  p.goto(base+"openings/studio.html?draft=1&root=start&manual=1");save("Global","c2c4")
  p.locator("#course-return").click();p.locator("[data-variation]").first.wait_for()
  card=p.locator("[data-variation]");vid=card.get_attribute("data-variation");card.get_by_role("link",name="Edit / assign").click()
  settle_creator_analysis()
  p.locator("#course-save").click();p.locator("#save-course").select_option("white");p.locator("#save-chapter").select_option("white-main");p.locator("#save-section").select_option("white-general");p.locator("#save-form button[type=submit]").click();p.wait_for_url("**/studio.html?course=white&variation="+vid+"**")
  settle_creator_analysis()
  print("FLEXIBLE_CREATOR_AUTO_ENGINE_READY_PASS",flush=True)
  p.goto(base+"openings/course.html?course=white")
  expect(p.locator("#course-count")).to_contain_text("4 saved variations",timeout=30000)
  assert p.locator('[data-variation="'+vid+'"]').count()==1
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  enter_management();p.once("dialog",lambda d:d.accept());p.locator('[data-section="white-general"]').get_by_role("button",name="Delete section").click()
  assert p.locator('[data-section="white-general"]').count()==0 and p.locator('[data-variation]').count()==4
  p.once("dialog",lambda d:d.accept());p.locator('[data-chapter="white-main"]').get_by_role("button",name="Delete chapter").click()
  assert p.locator('[data-chapter]').count()==0 and p.locator('[data-variation]').count()==4
  p.once("dialog",lambda d:d.accept());p.locator("#delete-course").click();p.wait_for_url("**/openings/")
  p.goto(base+"openings/inbox.html");expect(p.locator("[data-variation]")).to_have_count(4,timeout=30000)
  p.once("dialog",lambda d:d.accept());p.locator('[data-variation="'+vid+'"]').get_by_role("button",name="Delete variation").click()
  assert p.locator("[data-variation]").count()==3
  p.reload();expect(p.locator("[data-variation]")).to_have_count(3,timeout=30000)
  assert not err,err;browser.close()
print("FLEXIBLE_REPERTOIRE_BROWSER_PASS",flush=True)
