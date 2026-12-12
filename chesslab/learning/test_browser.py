"""Independent primary UX, real Stockfish alternative feedback, puzzle phases."""
import functools,http.server,threading,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();base=f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":1280,"height":900});errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.route("https://tablebase.lichess.ovh/**",lambda r:r.abort())
  p.goto(base);p.wait_for_function("document.querySelectorAll('progress').length===2")
  p.locator('[data-course="capablanca"]').get_by_role("link",name="Open course").click()
  for n in (1,2,3):
   ch=p.locator(f'[data-chapter="{n}"]');assert ch.get_by_role("link",name="Learn",exact=True).get_attribute("href").endswith(f"chapter={n}&phase=learn")
   assert ch.locator("details").count()==0 and ch.locator(".chapter-actions a").count()==3
   p.wait_for_function(f"document.querySelector('#learning-{n}').textContent.includes('not learned')")
  # Real engine comparison against deliberately suboptimal repertoire book move.
  p.evaluate("""()=>localStorage.setItem('chesslab-repertoire-courses-v1',JSON.stringify({schema:1,courses:[{id:'qa',name:'QA Black',color:'black',chapters:[{id:'ch',name:'Main',sections:[{id:'sec',name:'Lines',variations:[{id:'v1',name:'One',path:['e2e4','a7a6']},{id:'v2',name:'Two',path:['d2d4','d7d5']}]}]}]}]}))""")
  p.goto(base+"learning/line.html?course=qa&phase=learn")
  p.wait_for_function("document.querySelector('#status')?.textContent==='Your move — Black.'")
  assert p.locator("#board button").first.get_attribute("data-square")=="h1"
  assert p.locator(".learning-arrow").get_attribute("data-from")=="a7" and p.locator(".learning-arrow").get_attribute("data-to")=="a6"
  assert p.locator(".learning-arrow").evaluate("(e)=>getComputedStyle(e).pointerEvents")=="none"
  def move(u):
   p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
  fen=p.locator("#board").get_attribute("data-fen");move("e7e5")
  p.wait_for_function("!document.querySelector('#status')?.textContent.startsWith('Checking')",timeout=90000)
  assert "Good move" in p.locator("#status").inner_text(),p.locator("#status").inner_text()
  assert p.locator("#board").get_attribute("data-fen")==fen
  assert "0 learned" in p.locator("#summary").inner_text()
  p.locator(".cl-auto-next input").check();move("a7a6")
  p.wait_for_function("document.querySelector('#item')?.textContent==='Two' && document.querySelector('#status')?.textContent==='Your move — Black.'")
  assert p.locator(".learning-arrow").get_attribute("data-from")=="d7"
  move("d7d5");p.wait_for_function("document.querySelector('#status')?.textContent==='Line learned.'")
  assert p.locator(".learning-arrow").count()==0
  assert "2 learned" in p.locator("#summary").inner_text()
  p.locator("#other-mode").click();p.wait_for_function("document.querySelector('#status')?.textContent==='Your move — Black.'")
  assert p.locator("#hint").is_visible() and p.locator(".learning-arrow").count()==0
  p.locator(".monk-toggle").click();assert p.locator("#board").is_visible()
  move("a7a6");p.wait_for_function("document.querySelector('#item')?.textContent==='Two' && document.querySelector('#status')?.textContent==='Your move — Black.'")
  move("d7d5");p.wait_for_function("document.querySelector('#status')?.textContent==='Line trained.'")
  p.keyboard.press("Escape");assert "2 trained" in p.locator("#summary").inner_text()
  p.locator(".cl-auto-next input").uncheck()
  p.goto(base+"openings/course.html?course=qa")
  assert p.locator("#learning-actions").get_by_role("link",name="Relearn",exact=True).count()==1
  assert p.locator("#learning-actions").get_by_role("link",name="Retrain",exact=True).count()==1
  ch=p.locator(".course-chapter").first
  assert ch.get_by_role("link",name="Relearn",exact=True).count()>=1 and ch.get_by_role("link",name="Retrain",exact=True).count()>=1
  p.locator("#learning-actions").get_by_role("link",name="Relearn",exact=True).click()
  p.wait_for_function("document.querySelector('.learning-arrow')?.dataset.from==='a7'")
  p.locator(".monk-toggle").click();assert p.locator(".learning-arrow").is_visible()
  p.keyboard.press("Escape");move("a7a6")
  p.wait_for_function("document.querySelector('#status')?.textContent==='Line relearned.'")
  assert "2 trained" in p.locator("#summary").inner_text()
  p.goto(base+"openings/course.html?course=qa")
  p.locator("#learning-actions").get_by_role("link",name="Retrain",exact=True).click()
  p.wait_for_function("document.querySelector('#status')?.textContent==='Your move — Black.'")
  assert p.locator(".learning-arrow").count()==0
  # Black retrain: source-only, then arrow, without changing the decision.
  def hint_twice(expected=None):
   assert p.locator(".learning-arrow").count()==0
   assert p.locator(".hint-source").count()==0
   fen=p.locator("#board").get_attribute("data-fen")
   before=p.locator("#fen").text_content() if p.locator("#fen").count() else None
   p.locator("#hint").click()
   source=p.locator("#board .hint-source")
   assert source.count()==1 and source.is_visible()
   assert p.locator(".learning-arrow").count()==0 and p.locator("#board .target").count()==0
   assert p.locator("#hint").inner_text()=="Show move"
   p.locator("#hint").click()
   arrow=p.locator(".learning-arrow")
   assert arrow.is_visible() and arrow.evaluate("(e)=>getComputedStyle(e).pointerEvents")=="none"
   u=arrow.get_attribute("data-from")+arrow.get_attribute("data-to")+(arrow.get_attribute("data-promotion") or "")
   assert source.get_attribute("data-square")==u[:2]
   assert expected is None or u==expected,(u,expected)
   assert p.locator("#hint").is_disabled()
   assert p.locator("#board").get_attribute("data-fen")==fen
   if before is not None:assert p.locator("#fen").text_content()==before
   return u
  p.locator(".monk-toggle").click()
  hint_twice("a7a6");move("a7a6")
  p.wait_for_function("document.querySelector('#status')?.textContent.includes('Repeat without hints')")
  p.keyboard.press("Escape")
  assert "2 trained" in p.locator("#summary").inner_text()
  # A fresh White repertoire exercises the successive-move hint reset,
  # assisted training exclusion, clean repeat, and ordinary retraining.
  p.evaluate("""()=>{const d=JSON.parse(localStorage.getItem('chesslab-repertoire-courses-v1'));d.courses.push({id:'hintqa',name:'Hint QA',color:'white',chapters:[{id:'hc',name:'Main',sections:[{id:'hs',name:'Lines',variations:[{id:'hv',name:'Two decisions',path:['e2e4','e7e5','g1f3','b8c6']}]}]}]});localStorage.setItem('chesslab-repertoire-courses-v1',JSON.stringify(d))}""")
  for phase in ("learn","train","train","retrain"):
   p.goto(base+"learning/line.html?course=hintqa&phase="+phase)
   p.wait_for_function("document.querySelector('#status')?.textContent==='Your move — White.'")
   assert p.locator("#board button").first.get_attribute("data-square")=="a8"
   if phase=="learn":
    assert not p.locator("#hint").is_visible()
    assert p.locator(".learning-arrow").get_attribute("data-from")=="e2"
   else:
    assert p.locator(".learning-arrow").count()==0
   assisted_train=phase=="train" and not p.evaluate("sessionStorage.getItem('hintqa-assisted')")
   if assisted_train:hint_twice("e2e4")
   move("e2e4")
   p.wait_for_function("document.querySelector('#board')?.dataset.fen?.split(' ')[0]==='rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR'")
   if phase!="learn":
    assert p.locator(".learning-arrow").count()==0 and p.locator(".hint-source").count()==0
    assert p.locator("#hint").inner_text()=="Hint"
   if assisted_train:hint_twice("g1f3")
   move("g1f3")
   expected="Line learned." if phase=="learn" else "Line completed. Repeat without hints or deviations to mark it trained." if assisted_train else "Line retrained." if phase=="retrain" else "Line trained."
   p.wait_for_function("s=>document.querySelector('#status')?.textContent===s",arg=expected)
   if assisted_train:
    assert "0 trained" in p.locator("#summary").inner_text()
    p.evaluate("sessionStorage.setItem('hintqa-assisted','1')")
   elif phase!="learn":assert "1 trained" in p.locator("#summary").inner_text()
  # Real bad alternative: after 1.e4 e5 2.Qh5 Nc6 3.Bc4, Black's
  # 3...Nf6?? permits Qxf7#. The prescribed 3...g6 prevents that mate.
  p.evaluate("""()=>{const d=JSON.parse(localStorage.getItem('chesslab-repertoire-courses-v1'));d.courses.push({id:'badqa',name:'Tactical QA',color:'black',chapters:[{id:'badch',name:'Main',sections:[{id:'badsec',name:'Lines',variations:[{id:'badline',name:'Defend mate',path:['e2e4','e7e5','d1h5','b8c6','f1c4','g7g6']}]}]}]});localStorage.setItem('chesslab-repertoire-courses-v1',JSON.stringify(d))}""")
  p.goto(base+"learning/line.html?course=badqa&phase=learn")
  for u in ["e7e5","b8c6"]:
   p.wait_for_function("(u)=>document.querySelector('.learning-arrow')?.dataset.from===u.slice(0,2)&&document.querySelector('.learning-arrow')?.dataset.to===u.slice(2,4)",arg=u);move(u)
  p.wait_for_function("document.querySelector('.learning-arrow')?.dataset.from==='g7' && document.querySelector('.learning-arrow')?.dataset.to==='g6'")
  fen=p.locator("#board").get_attribute("data-fen");move("g8f6")
  p.wait_for_function("!document.querySelector('#status')?.textContent.startsWith('Checking')",timeout=90000)
  assert "Bad move" in p.locator("#status").inner_text(),p.locator("#status").inner_text()
  assert p.locator("#board").get_attribute("data-fen")==fen
  # Unavailable analysis must not grade the move or change the board.
  # Force an actual cache miss: the earlier a7a6/e7e5 comparison can now
  # legitimately be answered from persistent storage without a worker.
  p.evaluate("""async()=>{const db=await new Promise((resolve,reject)=>{const r=indexedDB.open('chesslab-opening-analysis-v1',1);r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)});try{await new Promise((resolve,reject)=>{const tx=db.transaction('engine','readwrite');tx.objectStore('engine').clear();tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error)})}finally{db.close()}}""")
  p.goto(base+"learning/line.html?course=badqa&phase=learn")
  p.route("**/stockfish-19-lite-single.js",lambda r:r.abort())
  p.wait_for_function("document.querySelector('#status')?.textContent==='Your move — Black.'")
  fen=p.locator("#board").get_attribute("data-fen");move("a7a6")
  p.wait_for_function("!document.querySelector('#status')?.textContent.startsWith('Checking')",timeout=90000)
  assert "Analysis unavailable" in p.locator("#status").inner_text() and p.locator("#board").get_attribute("data-fen")==fen
  assert "0 learned" in p.locator("#summary").inner_text()
  p.unroute("**/stockfish-19-lite-single.js")
  # Exact objective engines still decide every puzzle move. New phase counts
  # update only after actual completion, then Train contains learned IDs.
  for route,scope in (("v02/","kpk"),("kpkp/","kpkp")):
   p.goto(base+route+"?phase=train");p.wait_for_function("typeof p!=='undefined' && !!p")
   if scope=="kpkp":p.wait_for_function("!!choices && !busy")
   assert not p.locator(".stats").is_visible() and not p.locator(".controls").is_visible()
   first=p.evaluate("p.id")
   # First hint only identifies a piece; second identifies an exact
   # objective-preserving move. Complete this attempt with assistance.
   u=hint_twice()
   if scope=="kpk":
    assert p.evaluate("(u)=>C.legal(s).some(m=>C.square(displaySquare(m.f))+C.square(displaySquare(m.to))+(m.promo||'').toLowerCase()===u&&(C.score(m.s,T)>1)===(p.t===0))",u)
    p.locator("#flip").click()
    assert p.locator(".learning-arrow").get_attribute("data-from")==u[:2]
    p.locator("#flip").click()
    p.evaluate("()=>{for(let i=0;i<220&&!ended;i++)move(C.best(s,T));if(!ended)throw Error('not complete')}")
   else:
    assert p.evaluate("(u)=>choices.some(a=>a.uci===u&&a.v===p.objective)",u)
    p.evaluate("async()=>{for(let i=0;i<500&&!ended;i++){submit(choices[0].m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error('lookup failed')}if(!ended)throw Error('not complete')}")
   assert p.locator(".learning-arrow").count()==0
   assert not p.evaluate("(x)=>ChessLabLearning.state(x[0],x[1],x[1]).trained",[scope,first])
   p.reload();p.wait_for_function("typeof p!=='undefined' && !!p")
   if scope=="kpkp":p.wait_for_function("!!choices && !busy")
   assert p.evaluate("p.id")==first and p.locator(".learning-arrow").count()==0
   if scope=="kpk":p.evaluate("()=>{for(let i=0;i<220&&!ended;i++)move(C.best(s,T));if(!ended)throw Error('not complete')}")
   else:p.evaluate("async()=>{for(let i=0;i<500&&!ended;i++){submit(choices[0].m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error('lookup failed')}if(!ended)throw Error('not complete')}")
   assert p.evaluate("(x)=>ChessLabLearning.state(x[0],x[1],x[1]).trained",[scope,first])
   p.goto(base+route+"?phase=retrain");p.wait_for_function("typeof p!=='undefined' && !!p")
   assert p.evaluate("list.length")==1 and p.evaluate("p.id")==first
   if scope=="kpkp":p.wait_for_function("!!choices && !busy")
   hint_twice()
   assert p.evaluate("(x)=>ChessLabLearning.state(x[0],x[1],x[1]).trained",[scope,first])
   p.set_viewport_size({"width":375,"height":812});assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
   p.set_viewport_size({"width":1280,"height":900})
  # Seed all current chapter lines as learned/trained; chapter actions
  # become Relearn/Retrain, and adding/editing a line restores Learn/Train.
  # Let every real chapter summary finish before reload/navigation. In WebKit,
  # interrupting the sequential fetches can report a page error on navigation.
  def wait_chapter_summaries():
   p.wait_for_function(r"""()=>[1,2,3].every(n=>{const t=document.querySelector('#learning-'+n)?.textContent||'';return /^\d+ learned · \d+ not learned · \d+ trained · \d+ not trained$/.test(t)})""",timeout=30000)
   p.wait_for_load_state("networkidle",timeout=30000)
   assert not errors,errors
  p.goto(base+"classics/capablanca/course.html")
  wait_chapter_summaries()
  p.evaluate("""async()=>{const {bookItems}=await import('../../learning/line-items.mjs');for(const x of await bookItems(1)){ChessLabLearning.record('capablanca:1',x.id,x.revision,'learn',{complete:true});ChessLabLearning.record('capablanca:1',x.id,x.revision,'train',{complete:true,clean:true})}}""")
  p.reload();wait_chapter_summaries()
  p.wait_for_function("document.querySelector('[data-chapter=\"1\"] .chapter-actions a').textContent==='Relearn'")
  ch=p.locator('[data-chapter="1"]');assert ch.get_by_role("link",name="Retrain",exact=True).count()==1
  ch.get_by_role("link",name="Relearn",exact=True).click();p.wait_for_function("document.querySelector('.learning-arrow')!==null")
  assert p.locator("#board button").count()==64
  assert not errors,errors;browser.close()
print("TRAIN_LEARN_BROWSER_PASS",flush=True)
