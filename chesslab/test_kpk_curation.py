"""Verify KPK curation against every exact root and exercise the two progress universes."""
import functools,http.server,threading,os,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
PUBLIC=os.getenv("CHESSLAB_KPK_PUBLIC")
if PUBLIC:
 base=PUBLIC.rstrip("/")+"/"
 deadline=time.monotonic()+600
 while True:
  try:
   for path in ["index.html","catalogue.js","kpk-curation.js","v02/index.html","v02/app.js","v02/positions.js","learning/puzzle-hint.js"]:
    with urllib.request.urlopen(base+path+"?audit="+str(time.time_ns()),timeout=20) as res:assert res.read()==(ROOT/path).read_bytes(),path
   break
  except Exception:
   if time.monotonic()>=deadline:raise
   time.sleep(10)
 print("KPK_CURATION_PUBLIC_ASSETS_PASS",flush=True)
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=PUBLIC.rstrip("/")+"/" if PUBLIC else f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch()
  p=browser.new_page(viewport={"width":375,"height":812})
  p.goto(base+"v02/?phase=train")
  p.wait_for_function("typeof p!=='undefined' && !!p")
  audit=p.evaluate("""()=>{const exact=POSITIONS.filter(a=>a.t===1&&C.legal({w:a.w,b:a.b,p:a.p,t:a.t,kind:a.kind}).some(m=>m.s===null&&C.score(m.s,T)<=1));
    const warm=ChessLabKpkCuration.warmups(POSITIONS),active=ChessLabKpkCuration.active(POSITIONS);
    if(JSON.stringify(exact.map(x=>x.id))!==JSON.stringify(warm.map(x=>x.id)))throw Error('Warmup set differs from exact legal capture audit');
    if(warm.some(x=>x.pv.length!==1||x.terminal!=='draw'))throw Error('Unexpected warmup reference');
    if(list.some(ChessLabKpkCuration.isWarmup)||list.length!==active.length)throw Error('Primary queue mismatch');
    return {all:POSITIONS.length,warm:warm.length,active:active.length,wins:active.filter(x=>!x.t).length,draws:active.filter(x=>x.t).length}}""")
  assert audit=={"all":218,"warm":14,"active":204,"wins":139,"draws":65},audit
  assert "204 not trained" in p.locator("#primary-progress").inner_text()
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  # Complete the active syllabus in synthetic storage, retaining a prior warmup record.
  p.evaluate("""()=>{for(const a of POSITIONS)if(!ChessLabKpkCuration.isWarmup(a)||a.id==='KPK-12579')ChessLabLearning.record('kpk',a.id,a.id,'train',{complete:true,clean:true,puzzle:true})}""")
  p.goto(base)
  card=p.locator('[data-course="kpk"]')
  p.wait_for_function("document.querySelector('[data-course=kpk]')?.textContent.includes('204 trained')")
  assert card.get_by_role("link",name="Retrain",exact=True).count()==1
  assert "14 optional basic captures" in card.inner_text()
  card.get_by_role("link",name="Retrain",exact=True).click()
  p.wait_for_function("typeof p!=='undefined' && !!p")
  assert p.evaluate("list.length")==204
  assert p.evaluate("!list.some(ChessLabKpkCuration.isWarmup)")
  assert p.evaluate("ChessLabLearning.state('kpk','KPK-12579','KPK-12579').trained")
  p.goto(base+"v02/")
  p.wait_for_function("typeof p!=='undefined' && !!p")
  assert p.evaluate("list.length")==204
  p.locator("#collection").select_option("warmup")
  assert p.evaluate("list.length===14 && list.every(ChessLabKpkCuration.isWarmup)")
  p.locator("#collection").select_option("archive")
  assert p.evaluate("list.length")==218
  browser.close()
print("KPK_CURATION_PASS",audit,flush=True)
