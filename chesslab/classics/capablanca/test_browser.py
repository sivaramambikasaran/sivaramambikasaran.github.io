import functools,http.server,threading,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
data=json.loads((Path(__file__).parent/"chapter1.json").read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width,height in [(1440,1000),(390,844)]:
            page=browser.new_page(viewport={"width":width,"height":height});errors=[];remote=[]
            page.on("pageerror",lambda e:errors.append(str(e)));page.on("request",lambda r:remote.append(r.url) if not r.url.startswith(url.split("/classics/")[0]) else None)
            page.goto(url);page.wait_for_function("document.querySelectorAll('#board button').length===64")
            for section in range(1,9):
                page.locator("#section").select_option(str(section))
                if section==5:
                    assert page.locator("#concept").is_visible()
                    page.locator("#concept button").nth(1).click()
                    assert "Correct." in page.locator("#concept").inner_text()
                    continue
                for i,r in enumerate(data["records"]):
                    if r["section"]!=section:continue
                    page.locator("#example").select_option(str(i))
                    assert page.locator("#status").inner_text().startswith("0 /")
                    page.locator("#next").click();page.locator("#back").click();page.locator("#end").click()
                    assert page.locator("#status").inner_text().startswith(str(len(r["line"]))+" /")
                    if r.get("end")=="mate":assert page.locator("#turn").inner_text()=="Checkmate"
                    page.locator("#restart").click();assert page.locator("#board button").count()==64
                    for j in range(1,len(r["alternatives"])+1):
                        page.locator("#variation").select_option(str(j));page.locator("#end").click()
                        assert "End of illustrative variation" in page.locator("#status").inner_text() or "Checkmate" in page.locator("#status").inner_text()
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(width,section,i)
            assert not remote and not errors,(remote,errors)
            page.screenshot(path=str(Path(__file__).parent/f"study-{width}.png"))
            page.close()
        browser.close()
print("CAPABLANCA_CHAPTER_BROWSER_PASS 21 examples, 8 sections, all staged variations, desktop/mobile",flush=True)
