"""Independent cold-load, navigation and real-data dashboard regression."""
import functools,http.server,threading,time,json,sys,statistics
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=sys.argv[1] if len(sys.argv)>1 else f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        measurements=[]
        for width,height in [(1440,1000),(1024,768),(390,844),(375,667)]:
            ctx=browser.new_context(viewport={"width":width,"height":height})
            ctx.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
            page=ctx.new_page();requests=[];errors=[]
            page.on("request",lambda req:requests.append(req.url))
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.add_init_script("window.Worker=function(){throw Error('Unexpected engine during cold manual opening')}")
            start=time.monotonic()
            page.goto(base+"openings/?manual=1",wait_until="domcontentloaded")
            page.wait_for_function("document.querySelectorAll('#board button').length===64 && [...document.querySelectorAll('#board img')].every(i=>i.complete&&i.naturalWidth)")
            elapsed=round(1000*(time.monotonic()-start),1)
            page.wait_for_function("document.querySelector('#workspace-coverage-note').textContent.includes('unknown')")
            assert page.locator("#workspace-coverage-value").text_content().strip()=="—"
            assert not page.locator("#workspace-progress").is_visible()
            assert page.locator(".cl-appearance-dialog").count()==0
            assert not any(".wasm" in u or "/packs/" in u or "/databases/" in u or "explorer.lichess" in u or "stockfish-19" in u for u in requests),requests
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            if width<761:assert page.locator("#board").bounding_box()["y"]<240
            if width>=1150:
                assert not page.locator(".workspace-sidebar").is_visible()
                page.locator(".advanced-tools").evaluate("(e)=>e.open=true")
                page.locator(".coverage-planner summary").click()
                assert page.locator(".coverage-planner").evaluate("(e)=>e.open")
                page.locator(".advanced-tools").evaluate("(e)=>e.open=true")
                page.locator(".manage-repertoire summary").click()
                assert page.locator(".manage-repertoire").evaluate("(e)=>e.open")
                page.locator("#auto").evaluate("(e)=>e.checked=false")
                page.locator("#color").select_option("black")
                assert page.locator("#color").input_value()=="black"
                assert "color=black" in page.locator(".workspace-training [data-drill=exam]").get_attribute("href")
                page.locator(".monk-toggle").click()
                assert not page.locator(".recommendation-panel").is_visible() and page.locator("#board").is_visible()
                page.keyboard.press("Escape")
                assert page.locator(".recommendation-panel").is_visible()
                page.screenshot(path=str(ROOT/"appearance-workspace-desktop-qa.png"))
            elif width==390:
                page.screenshot(path=str(ROOT/"appearance-workspace-mobile-qa.png"))
            assert not errors,errors
            measurements.append({"viewport":[width,height],"board_ready_ms":elapsed,"requests":len(requests)})
            ctx.close()
        ctx=browser.new_context(viewport={"width":1440,"height":1000})
        page=ctx.new_page()
        page.add_init_script("if(!localStorage.getItem('chesslab-appearance-v1'))localStorage.setItem('chesslab-appearance-v1',JSON.stringify({site:'purple',board:'purple',contrast:'medium',pieces:'cburnett'}))")
        page.goto(base+"openings/drill.html?color=black&root=start&mode=exam")
        page.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert page.evaluate("ChessLabAppearance.get().site")== "magenta"
        assert page.evaluate("ChessLabAppearance.get().board")== "magenta"
        assert page.locator("#drill-color").input_value()=="black"
        assert page.locator("#drill-root").input_value()=="start"
        assert page.locator("#drill-mode").input_value()=="exam"
        assert page.locator("#drill-abandon").is_disabled()
        print("WORKSPACE_PASS",json.dumps(measurements),flush=True)
        browser.close()
