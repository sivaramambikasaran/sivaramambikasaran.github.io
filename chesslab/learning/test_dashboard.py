"""Read-only dashboard acceptance with genuine revision identities and legacy review data."""
import functools,http.server,threading,os,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=os.getenv("CHESSLAB_NAV_PUBLIC")
BROWSER=os.getenv("CHESSLAB_NAV_BROWSER","chromium")
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
if PUBLIC:
 base=PUBLIC.rstrip("/")+"/"
 files=["learning/dashboard.html","learning/dashboard.css","learning/dashboard.mjs","learning/progress.js","learning/line-items.mjs","learning/flashcard-items.mjs","openings/repertoire-courses.mjs","course-index.json","kpk-curation.js","index.html","catalogue.css"]+[f"classics/capablanca/chapter{n}.json" for n in (1,2,3)]
 deadline=time.monotonic()+600
 while True:
  try:
   for path in files:
    with urllib.request.urlopen(base+path+"?audit="+str(time.time_ns()),timeout=20) as r:assert r.read()==(ROOT/path).read_bytes(),path
   break
  except Exception:
   if time.monotonic()>=deadline:raise
   time.sleep(10)
 print("DASHBOARD_PUBLIC_BYTES_PASS",len(files),flush=True)
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel="chrome") if BROWSER=="chrome" else getattr(pw,BROWSER).launch()
  p=browser.new_page(viewport={"width":1440,"height":900});errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto(base);p.get_by_role("link",name="My learning dashboard",exact=True).click()
  p.wait_for_function("document.querySelector('#dashboard-status').textContent.includes('Progress loaded')")
  assert p.evaluate("localStorage.length")==0
  seed=p.evaluate("""async()=>{
   const {bookItems,repertoireItems}=await import('./line-items.mjs'),{defaults}=await import('../openings/repertoire-courses.mjs'),{flashcards,record}=await import('./flashcard-items.mjs');
   const P=ChessLabLearning,items=await bookItems(1),d=defaults(),index=await (await fetch('../course-index.json')).json();
   d.courses[0].chapters[0].sections[0].variations.push({id:'qa-e4',name:'QA opening',path:['e2e4','e7e5']},{id:'qa-d4',name:'QA stale revision',path:['d2d4','d7d5']});
   d.inbox.push({id:'qa-inbox',name:'Unassigned QA',color:'white',path:['g1f3']});
   localStorage.setItem('chesslab-repertoire-courses-v1',JSON.stringify(d));
   for(const x of items)P.record('capablanca:1',x.id,x.revision,'learn',{complete:true});
   P.record('capablanca:1',items[0].id,items[0].revision,'train',{complete:true,clean:true});
   P.record('capablanca:1','deleted-id','old','learn',{complete:true});
   const rows=repertoireItems(d.courses[0]);
   P.record('repertoire:white',rows[0].id,rows[0].revision,'learn',{complete:true});
   P.record('repertoire:white',rows[1].id,'stale','learn',{complete:true});
   record('capablanca:1',flashcards(items)[0],true);
   const active=ChessLabKpkCuration.active(index.kpk);
   for(const id of active)P.record('kpk',id,id,'train',{complete:true,clean:true,puzzle:true});
   P.record('kpk','deleted-puzzle','deleted-puzzle','train',{complete:true,clean:true,puzzle:true});
   localStorage.setItem('chesslab-v2',JSON.stringify({reviews:{[active[0]]:{due:Date.now()-1000,success:true}},cycle:null,archive:[]}));
   return {storage:Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)])),bookCount:items.length,active:active.length}
  }""")
  p.reload();p.wait_for_function("document.querySelector('#dashboard-status').textContent.includes('Progress loaded')")
  def metric(name):return int(p.locator('[data-metric="'+name+'"] strong').inner_text())
  assert metric("Courses completed")==1
  assert metric("Variations learned")==seed["bookCount"]+1
  assert metric("Variations trained")==1 and metric("Endgames trained")==seed["active"]==204
  ch=p.locator('[data-scope="capablanca:1"]');assert ch.get_by_role("link",name="Relearn",exact=True).count()==1
  assert ch.get_by_role("link",name="Train",exact=True).count()==1
  assert ch.get_by_role("progressbar",name="Flashcards latest unaided correct").get_attribute("aria-valuenow")=="1"
  rep=p.locator('[data-scope="repertoire:white"]')
  assert rep.get_by_role("progressbar",name="Learned",exact=True).get_attribute("aria-valuenow")=="1"
  assert rep.get_by_role("progressbar",name="Learned",exact=True).get_attribute("aria-valuemax")=="2"
  assert "1 unassigned variations" in p.locator("#dashboard-inbox").inner_text()
  kpk=p.locator('[data-scope=kpk]');assert kpk.get_by_role("link",name="Retrain",exact=True).count()==1
  assert "1 scheduled reviews due" in kpk.inner_text()
  assert "collection=archive" in kpk.get_by_role("link",name="Review due / new").get_attribute("href")
  assert p.locator("#dashboard-next .dashboard-task").first.get_by_role("link",name="Review due / new").count()==1
  assert p.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))")==seed["storage"]
  p.set_viewport_size({"width":375,"height":812});assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  p.screenshot(path=str(ROOT/"navigation-audit"/"dashboard-seeded-mobile.png"),full_page=True)
  p.evaluate("localStorage.setItem('chesslab-learning-v1','broken json')")
  p.reload();p.wait_for_function("document.querySelector('#dashboard-status').textContent.includes('Some progress is unavailable')")
  assert "known records" in p.locator("#dashboard-overview").inner_text()
  assert p.evaluate("localStorage.getItem('chesslab-learning-v1')")=="broken json"
  assert not errors,errors
  browser.close()
print("DASHBOARD_PROGRESS_READONLY_AND_RECOMMENDATIONS_PASS",BROWSER,flush=True)
