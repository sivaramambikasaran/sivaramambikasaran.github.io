"""Independent public asset identity and browser smoke for classical course."""
import hashlib,json,time
from pathlib import Path
from urllib.request import Request,urlopen
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2];DIR=Path(__file__).parent
BASE="https://sivaramambikasaran.com/chesslab/";C="classics/capablanca/"
paths=["index.html","catalogue.js","appearance/theme.css","appearance/theme.js","openings/style.css","openings/board-input.mjs","openings/vendor/chess.mjs","v02/core.js","v02/table-P.js","v02/table-Q.js","v02/table-R.js","completion.js"]
paths += [C+x for x in ["course.html","legacy.html","course.css","course.js","index.html","classic.css","chapter1.json","study.mjs","practice.html","practice.mjs","recall.html","recall.mjs","exact-oracle.mjs","local-facts.json","reference-facts.json","historical-study.pgn","modern-reference.pgn"]]
for attempt in range(12):
    failed=[]
    for path in paths:
        data=(ROOT/path).read_bytes();sha=hashlib.sha256(data).hexdigest()
        try:
            with urlopen(Request(BASE+path+"?verify="+sha[:16],headers={"Cache-Control":"no-cache","User-Agent":"ChessLab-classical-course-audit"}),timeout=20) as r:
                if r.read()!=data:failed.append(path)
        except Exception as e:failed.append(path+": "+str(e))
    if not failed:break
    print("CAPABLANCA_LIVE_RETRY",attempt+1,failed,flush=True)
    if attempt==11:raise SystemExit("Live byte mismatch")
    time.sleep(15)
print("CAPABLANCA_LIVE_BYTES_PASS",len(paths),flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844});errors=[];external=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.route("https://tablebase.lichess.ovh/**",lambda r:(external.append(r.request.url),r.abort()))
    page.goto(BASE);page.locator('[data-course="capablanca"]').get_by_role("link",name="Open course").click()
    page.wait_for_url("**/classics/capablanca/course.html")
    expect(page.locator('[data-chapter="1"] .chapter-actions a')).to_have_count(3,timeout=30000)
    assert page.locator('[data-chapter="1"] details').count()==0
    assert page.locator('[data-chapter="1"] .chapter-actions a').all_inner_texts()==["Learn","Train","Flashcards"]
    page.goto(BASE+C+"index.html")
    page.wait_for_function("document.querySelectorAll('#board button').length===64")
    page.locator("#section").select_option("8")
    page.locator("#end").click()
    assert page.locator("#turn").inner_text()=="Checkmate"
    page.goto(BASE+C+"practice.html?example=CF1921-I-03-009&mode=exam")
    page.wait_for_function("document.querySelector('#turn')?.textContent.startsWith('Your turn')")
    assert not page.locator("#hint").is_visible()
    u=json.loads((DIR/"reference-facts.json").read_text())["paths"]["9"][0]
    page.locator('#board [data-square="'+u[:2]+'"]').click();page.locator('#board [data-square="'+u[2:4]+'"]').click()
    page.wait_for_function("document.querySelector('#turn')?.textContent.startsWith('Your turn')")
    assert page.locator("#moves").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.goto(BASE+C+"recall.html")
    page.wait_for_function("document.querySelectorAll('#board button').length===64")
    assert page.locator("#example option").count()==21
    assert not external and not errors,(external,errors)
    print("CAPABLANCA_LIVE_BROWSER_PASS catalogue, study, cached seven-piece examination, mobile, recall",flush=True)
    browser.close()
