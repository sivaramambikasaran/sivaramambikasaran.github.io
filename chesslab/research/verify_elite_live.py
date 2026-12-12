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
 # Compact panels preserve exact W/D/B counts in the bar's accessible label
 # and tooltip, with proportional segments and rounded visible percentages.
 rows=page.locator("#recommendations [data-source=elite] article")
 assert rows.count()==len(top)
 assert rows.evaluate_all("(rows)=>rows.map(r=>r.dataset.uci)")==[m["uci"] for m in top]
 for i,m in enumerate(top):
  row=rows.nth(i);bar=row.locator(".compact-wdl")
  w,d,bk=m["white"],m["draws"],m["black"];games=w+d+bk
  assert row.locator(".move-ranks").inner_text()=="#"+str(i+1)
  assert row.locator(".compact-count span").nth(1).get_attribute("title")==f"{games:,} games"
  assert bar.get_attribute("aria-label")==f"White {w} wins, {d} draws, Black {bk} wins"
  assert bar.get_attribute("title")==f"White / Draw / Black: {w} / {d} / {bk}"
  for name,n in (("white",w),("draw",d),("black",bk)):
   segment=bar.locator(".wdl-"+name)
   assert segment.count()==int(n>0),(m,name)
   if n:
    assert float(segment.evaluate("(el)=>el.style.flexGrow"))==n,(m,name)
    pct=100*n/games
    assert segment.inner_text()==(str(int(pct+0.5))+"%" if pct>=19 else ""),(m,name)
 print("ELITE_COMPACT_EXACT_COUNTS_PASS",flush=True)
 page.locator("#color").select_option("white")
 ms=page.evaluate("""()=>{const t=performance.now();document.querySelector('#opponent-play').click();if(!document.querySelector('#turn').textContent.startsWith('White to move'))throw Error('No synchronous local reply');return performance.now()-t}""")
 assert "Lichess Elite union" in page.locator("#last-reply").inner_text()
 assert ms<100 and not requests and not errors,(ms,requests,errors)
 print("ELITE_LIVE_MASTERS_ONLY_PASS",json.dumps({"positions":len(raw["entries"]),"games":raw["games"],"reply_ms":ms,"remote_requests":len(requests),"top":top}),flush=True)
 b.close()
