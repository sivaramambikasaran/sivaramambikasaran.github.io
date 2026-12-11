import hashlib, pathlib, time, urllib.request, json
from playwright.sync_api import sync_playwright,expect
base="https://sivaramambikasaran.github.io/chesslab/"
root=pathlib.Path("chesslab")
d="classics/capablanca/"
files=["index.html","catalogue.js"]+[d+x for x in ["course.html","legacy.html","course.css","course.js","index.html","chapter2.html","chapter2.json","study2.mjs","practice2.html","practice2.mjs","recall2.html","recall2.mjs","assessment.html","assessment.mjs","engine-assessment.mjs","exact-oracle.mjs","chapter2-facts.json","chapter2-historical.pgn","chapter2-modern.pgn"]]
for attempt in range(12):
    try:
        for p in files:
            with urllib.request.urlopen(base+p+"?audit="+str(time.time_ns()),timeout=20) as response:
                assert hashlib.sha256(response.read()).digest()==hashlib.sha256((root/p).read_bytes()).digest(),p
        break
    except Exception as e:
        if attempt==11: raise
        print("Waiting for exact deployment:",e,flush=True);time.sleep(10)
print("CHAPTER2_LIVE_ASSETS_PASS",len(files),flush=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    page.route("**/tablebase.lichess.ovh/**",lambda route:route.abort())
    page.goto(base)
    page.locator('[data-course="capablanca"]').get_by_role("link",name="Open course").click()
    page.wait_for_url("**/classics/capablanca/course.html")
    expect(page.locator('[data-chapter="2"] .chapter-actions a')).to_have_count(3,timeout=30000)
    assert page.locator('[data-chapter="2"] details').count()==0
    assert page.locator('[data-chapter="2"] .chapter-actions a').all_inner_texts()==["Learn","Train","Flashcards"]
    page.goto(base+d+"chapter2.html")
    page.wait_for_function("document.querySelectorAll(\'#board button\').length===64")
    page.locator("#section").select_option("15")
    page.locator("#next").click()
    assert "1 /" in page.locator("#status").inner_text()
    page.locator("#train-example").click()
    page.wait_for_url("**/practice2.html?**")
    page.locator("#turn").wait_for()
    page.wait_for_function("document.querySelector('#turn')?.textContent.includes('Your turn')")
    page.locator("#hint").click()
    page.goto(base+d+"assessment.html?chapter=2")
    page.locator("#turn").wait_for()
    page.wait_for_function("document.querySelector('#turn')?.textContent.includes('Your turn')")
    assert "Chapter 2" in page.locator("#example option:checked").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    browser.close()
print("CHAPTER2_LIVE_BROWSER_PASS",flush=True)
