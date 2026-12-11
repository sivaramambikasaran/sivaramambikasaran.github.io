"""Independent schema-1 fixture: read-only loading, actual UI relocation and progress preservation."""
import functools,http.server,threading,os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=os.environ.get("CHESSLAB_PUBLIC_BASE",f"http://127.0.0.1:{server.server_port}/").rstrip("/")+"/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":375,"height":812});errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto(base+"openings/course.html?course=white")
  fixture=p.evaluate("""()=>{const d={schema:1,courses:[{id:'white',name:'White',color:'white',chapters:[{id:'old-ch',name:'Old chapter',sections:[{id:'old-sec',name:'Old section',variations:[{id:'old-line',name:'Old line',path:['e2e4','e7e5']}]}]}]}]};const revision=JSON.stringify(['white',['e2e4','e7e5']]);const progress={'repertoire:white':{'old-line':{revision,learned:true,trained:true}}};const seed={'chesslab-repertoire-courses-v1':JSON.stringify(d),'chesslab-learning-v1':JSON.stringify(progress),'chesslab-v2':JSON.stringify({reviews:{legacy:{success:true,streak:1,due:123}},archive:[],cycle:null}),'chesslab-flashcards-v1':'{}'};for(const [k,v] of Object.entries(seed))localStorage.setItem(k,v);return seed}""")
  p.reload();p.wait_for_function("document.querySelector('#learning-progress')?.textContent.includes('1 trained')")
  assert p.evaluate("keys=>Object.fromEntries(keys.map(k=>[k,localStorage.getItem(k)]))",list(fixture))==fixture
  p.locator("#manage-link").click();p.locator("#delete-course").wait_for(state="visible")
  # Deleting a section promotes the line without changing the original revision.
  p.once("dialog",lambda d:d.accept());p.locator('[data-section="old-sec"]').get_by_role("button",name="Delete section").click()
  p.wait_for_function("document.querySelector('[data-section=old-sec]')===null")
  p.goto(base+"openings/course.html?course=white")
  p.wait_for_function("document.querySelector('#learning-progress')?.textContent.includes('1 trained')")
  assert p.locator("#learning-actions a").all_inner_texts()==["Relearn","Retrain","Flashcards"]
  assert p.locator('[data-variation="old-line"]').count()==1
  assert p.evaluate("keys=>Object.fromEntries(keys.map(k=>[k,localStorage.getItem(k)]))",list(fixture)[1:])=={k:fixture[k] for k in list(fixture)[1:]}
  p.reload();p.wait_for_function("document.querySelector('#learning-progress')?.textContent.includes('1 trained')")
  assert not errors,errors
  browser.close()
print("EXISTING_PROGRESS_PRESERVATION_PASS",flush=True)
