"""Capture actual public beta, with a fresh local repertoire, no mocks."""
import base64,json
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE="https://sivaramambikasaran.com/chesslab/openings/?visualqa=1"
out=Path("visual-qa");out.mkdir(exist_ok=True)
def capture(page,name,full=False):
    file=out/(name+".jpg")
    page.screenshot(path=str(file),type="jpeg",quality=70,full_page=full,animations="disabled")
    data=base64.b64encode(file.read_bytes()).decode()
    for i in range(0,len(data),3000):print(f"VISUAL_{name}_{i//3000:04d} {data[i:i+3000]}",flush=True)
def wait_ready(page):
    page.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=150000)
    page.wait_for_function("document.querySelectorAll('#recommendations article').length>=3 && !document.querySelector('#sources').textContent.includes('cross-evaluating') && !document.querySelector('#sources').textContent.includes('loading')",timeout=150000)
def metrics(page):
    return page.evaluate("""()=>({viewport:[innerWidth,innerHeight],document:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],board:(()=>{const r=document.querySelector('#board').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})(),recommendations:[...document.querySelectorAll('#recommendations article')].map(a=>a.innerText),history:document.querySelector('#history').innerText,source:document.querySelector('#sources').innerText,role:document.querySelector('#role').innerText,buttons:[...document.querySelectorAll('.controls button')].map(b=>({text:b.innerText,rect:[b.offsetWidth,b.offsetHeight]}))})""")
with sync_playwright() as pw:
    b=pw.chromium.launch()
    page=b.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(BASE,wait_until="networkidle");wait_ready(page)
    print("DESKTOP_METRICS",json.dumps(metrics(page)),flush=True)
    assert page.locator("#board").bounding_box()["y"]<240
    capture(page,"DESKTOP",True)
    page.locator("#tree").evaluate("(e)=>e.closest('details').open=true")
    page.locator("#tree").scroll_into_view_if_needed()
    capture(page,"TREE")
    page.set_viewport_size({"width":390,"height":844})
    page.evaluate("scrollTo(0,0)")
    print("MOBILE_METRICS",json.dumps(metrics(page)),flush=True)
    assert page.locator("#board").bounding_box()["y"]<240
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    capture(page,"MOBILE_TOP")
    page.locator("#board").scroll_into_view_if_needed();capture(page,"MOBILE_BOARD")
    page.locator("#recommendations").locator("article").first.scroll_into_view_if_needed()
    capture(page,"MOBILE_RECS")
    print("PAGE_ERRORS",json.dumps(errors),flush=True)
    b.close()
