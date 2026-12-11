"""Verify the exact official Elite release with a real live Masters-only session."""
import hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright
f=Path("chesslab/openings/databases/elite-2025-11.json")
raw=json.loads(f.read_bytes())
assert hashlib.sha256(f.read_bytes()).hexdigest()=="e725cd312024904a2c6527fd927a755cb07b1c19023d0faa21e1a66448f84fa6"
root=next(e for e in raw["entries"] if e["key"]=="r1bqkbnr/pppp1ppp/2n5/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R b KQkq -")
top=sorted(root["moves"],key=lambda m:(-m["white"]-m["draws"]-m["black"],m["uci"]))[:3]
with sync_playwright() as pw:
 b=pw.chromium.launch();page=b.new_page(viewport={"width":1440,"height":1000});errors=[];requests=[]
 page.on("pageerror",lambda e:errors.append(str(e)))
 page.route("https://explorer.lichess.ovh/**",lambda route:(requests.append(route.request.url),route.abort()))
 page.route("https://classicchess.com/**",lambda route:(requests.append(route.request.url),route.abort()))
 page.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'masters',ids:['elite'],verify:false}));window.Worker=function(){throw Error('No engine allowed in Masters-only')};""")
 page.goto("https://sivaramambikasaran.com/chesslab/openings/?manual=1",wait_until="networkidle")
 page.wait_for_function("document.querySelectorAll('#board button').length===64")
 page.locator(".database-settings").evaluate("(e)=>e.open=true")
 page.locator("#elite-download").click()
 page.wait_for_function("document.querySelector('#database-status').textContent.includes('25,111 positions')",timeout=120000)
 page.reload(wait_until="networkidle")
 page.wait_for_function("document.querySelector('#database-status').textContent.includes('25,111 indexed positions')",timeout=120000)
 page.locator("#color").select_option("black");page.locator(".settings summary").click();page.locator("#analyze").click()
 page.wait_for_function("document.querySelectorAll('#recommendations article').length===3")
 texts=page.locator("#recommendations .move-stats").all_inner_texts()
 for m,t in zip(top,texts):
  assert str(m["white"])+"/"+str(m["draws"])+"/"+str(m["black"]) in t,(m,t)
 page.locator("#color").select_option("white")
 ms=page.evaluate("""()=>{const t=performance.now();document.querySelector('#opponent-play').click();if(!document.querySelector('#turn').textContent.startsWith('White to move'))throw Error('No synchronous local reply');return performance.now()-t}""")
 assert "Lichess Elite union" in page.locator("#last-reply").inner_text()
 assert ms<100 and not requests and not errors,(ms,requests,errors)
 print("ELITE_LIVE_MASTERS_ONLY_PASS",json.dumps({"positions":len(raw["entries"]),"games":raw["games"],"reply_ms":ms,"remote_requests":len(requests),"top":top}),flush=True)
 b.close()
