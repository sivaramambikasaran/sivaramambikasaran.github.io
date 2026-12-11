"""Real browser screenshots of live desktop/mobile workspace using actual Elite data."""
import base64,io,json
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path("visual-qa");out.mkdir(exist_ok=True)
def shot(page,name):
 data=page.screenshot(type="jpeg",quality=75,animations="disabled")
 (out/(name+".jpg")).write_bytes(data)
 encoded=base64.b64encode(data).decode()
 for i in range(0,len(encoded),16000):print("VISUAL_"+name+"_"+str(i//16000).zfill(4),encoded[i:i+16000],flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch()
 for name,viewport in [("DESKTOP",{"width":1440,"height":1000}),("MOBILE",{"width":390,"height":844})]:
  page=browser.new_page(viewport=viewport);errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'masters',ids:['masters','elite'],verify:true}));""")
  page.goto("https://sivaramambikasaran.com/chesslab/openings/?manual=1",wait_until="networkidle")
  page.wait_for_function("document.querySelectorAll('#board button').length===64 && document.querySelector('.suggestion-frame') && document.querySelector('script[src*=studio19]')")
  assert not page.locator(".database-settings").evaluate("(e)=>e.open")
  assert not page.locator(".custom-controls").evaluate("(e)=>e.open")
  page.locator(".database-settings").evaluate("(e)=>e.open=true");page.locator("#elite-download").click()
  page.wait_for_function("document.querySelector('#database-status').textContent.includes('25,111 positions')",timeout=120000)
  page.locator(".database-settings").evaluate("(e)=>e.open=false")
  page.locator("#color").select_option("black");page.locator(".settings").evaluate("(e)=>e.open=true");page.locator("#analyze").click()
  page.wait_for_function("document.querySelectorAll('#recommendations article').length>=3",timeout=30000)
  page.wait_for_function("!document.querySelector('#sources').textContent.includes('loading')",timeout=30000)
  page.locator(".settings").evaluate("(e)=>e.open=false");page.evaluate("window.scrollTo(0,0)")
  page.wait_for_timeout(250)
  geom=page.evaluate("""()=>{const rect=s=>{const r=document.querySelector(s).getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};return {board:rect('#board'),frame:rect('.suggestion-frame'),height:document.documentElement.scrollHeight,overflow:document.documentElement.scrollWidth>innerWidth,groups:document.querySelectorAll('.database-group').length}}""")
  print("VISUAL_METRICS",name,json.dumps(geom),flush=True)
  assert not geom["overflow"] and geom["board"]["y"]<240 and geom["groups"]>=1 and not errors,(geom,errors)
  shot(page,name)
  if name=="MOBILE":page.locator(".suggestion-frame").scroll_into_view_if_needed();shot(page,"MOBILE_RECS")
  page.close()
 browser.close()
