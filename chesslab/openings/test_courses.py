"""Browser end-to-end named course workflow and long-line import."""
import functools,http.server,threading,json,sys
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parent
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=sys.argv[1] if len(sys.argv)>1 else f"http://127.0.0.1:{server.server_port}/openings/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();p=browser.new_page(viewport={"width":1440,"height":900});err=[];p.on("pageerror",lambda e:err.append(str(e)))
  p.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
  p.goto(url);p.locator('[data-course="white"]').get_by_role("link",name="Open course").click()
  p.wait_for_function("document.querySelector(\'#manage-link\')?.getAttribute(\'href\')?.includes(\'manage=1\')");p.locator("#manage-link").click();p.locator("#delete-course").wait_for(state="visible");p.wait_for_function("document.querySelectorAll('[data-chapter]').length===1")
  p.once("dialog",lambda d:d.accept("Sicilian Defense"));p.locator("#add-chapter").click()
  ch=p.locator("[data-chapter]").nth(1)
  p.once("dialog",lambda d:d.accept("Najdorf"));ch.get_by_role("button",name="Rename chapter").click()
  p.once("dialog",lambda d:d.accept("English Attack"));ch.get_by_role("button",name="Add section").click()
  sec=ch.locator(".course-section").nth(1);sec.get_by_role("link",name="Create variation").click()
  p.wait_for_function("document.querySelectorAll('#board button').length===64")
  for u in ["e2e4","c7c5","g1f3","d7d6"]:
   p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
  assert p.evaluate("localStorage.getItem('chesslab-opening-studio-v1')") is None
  p.locator("#course-save").click();p.locator("#save-name").fill("Main variation");p.locator("#save-form button[type=submit]").click()
  p.wait_for_url("**/studio.html?course=white&variation=**");p.locator("#course-return").click();p.wait_for_function("document.querySelector(\'#manage-link\')?.getAttribute(\'href\')?.includes(\'manage=1\')");p.locator("#manage-link").click();p.locator("#delete-course").wait_for(state="visible");p.locator("#all-variations").click()
  assert p.locator(".variation-row").count()==1 and "Najdorf / English Attack" in p.locator(".variation-row").inner_text()
  assert "1. e4 c5 2. Nf3 d6" in p.locator(".variation-row").inner_text()
  vid=p.locator(".variation-row").get_attribute("data-variation")
  # Train the exact saved line after completing Learn; no legacy drill credit.
  from urllib.parse import urljoin
  legacy=p.evaluate("localStorage.getItem('chesslab-opening-drill-v1')")
  for phase in ("learn","train","relearn","retrain"):
   p.goto(urljoin(url,"../learning/line.html?course=white&variation="+vid+"&phase="+phase))
   p.wait_for_function("document.querySelector('#status')?.textContent==='Your move — White.'")
   for u in ["e2e4","g1f3"]:
    p.wait_for_function("document.querySelector('#status')?.textContent==='Your move — White.'")
    p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
   expected={"learn":"Line learned.","train":"Line trained.","relearn":"Line relearned.","retrain":"Line retrained."}[phase]
   p.wait_for_function("s=>document.querySelector('#status')?.textContent===s",arg=expected)
  assert p.evaluate("localStorage.getItem('chesslab-opening-drill-v1')")==legacy
  p.locator("#contents").click()
  p.wait_for_function("document.querySelector('#manage-link')?.getAttribute('href')?.includes('manage=1')")
  assert p.locator("#learning-actions a").all_inner_texts()==["Relearn","Retrain","Flashcards"]
  p.locator("#manage-link").click();p.locator("#delete-course").wait_for(state="visible")
  b=chess.Board();seen={b.epd()};san=[]
  for i in range(42):
   for m in sorted(b.legal_moves,key=lambda x:x.uci()):
    q=b.copy();q.push(m)
    if not q.is_game_over() and q.epd() not in seen:break
   else:raise AssertionError("No fixture move")
   san.append(b.san(m));b.push(m);seen.add(b.epd())
  pgn=" ".join((str(i//2+1)+". " if i%2==0 else "")+s for i,s in enumerate(san))+" *"
  p.locator(".course-section").first.locator('input[type=file]').set_input_files({"name":"long.pgn","mimeType":"application/x-chess-pgn","buffer":pgn.encode()})
  p.wait_for_function("document.querySelector('#course-count').textContent.includes('2 saved variations')")
  p.locator("#all-variations").click();assert p.locator(".variation-row").count()==2
  assert "42 plies" in p.locator(".variation-row").first.inner_text()
  p.reload();p.locator("#all-variations").click();assert p.locator(".variation-row").count()==2
  p.set_viewport_size({"width":375,"height":812});assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  p.goto(url+"course.html?course=black");assert p.locator("#course-count").inner_text().endswith("0 saved variations")
  assert not err,err;browser.close()
print("REPERTOIRE_COURSE_PASS explicit chapter/section save, four exact learning phases, 42-ply import, persistence and isolation",flush=True)
