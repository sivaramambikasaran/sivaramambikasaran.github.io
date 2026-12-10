"""Real local Stockfish worker; mocked Masters separately; live endpoint probe."""
import functools,http.server,threading,json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":1100,"height":900})
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        url=f"http://127.0.0.1:{server.server_port}/openings/"
        mock={"white":50,"draws":40,"black":30,"moves":[{"uci":"g8f6","white":20,"draws":20,"black":20},{"uci":"f8c5","white":10,"draws":10,"black":10},{"uci":"f8b4","white":5,"draws":5,"black":5}]}
        page.route("https://explorer.lichess.ovh/**",lambda route:route.fulfill(json=mock,headers={"Access-Control-Allow-Origin":"*"}))
        page.goto(url+"?manual=1");page.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")== "dark"
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(20, 28, 27)"
        assert page.evaluate("getComputedStyle(document.querySelector('.layout>section')).backgroundColor") == "rgb(32, 44, 41)"
        assert page.evaluate("getComputedStyle(document.querySelector('#board [data-square=h1]')).backgroundColor") == "rgb(240, 217, 181)"
        assert page.evaluate("getComputedStyle(document.querySelector('#board [data-square=a1]')).backgroundColor") == "rgb(181, 136, 99)"
        print("OPENING_DARK_THEME_PASS",flush=True)
        assert page.locator("#depth").input_value()=="12"
        timings=page.evaluate("""async()=>{const {analyze}=await import('./sources.mjs?v=fast4');const p=['e2e4','e7e5','g1f3','b8c6','b1c3'];const run=async(depth)=>{const t=performance.now(),r=await analyze(p,{depth});return {ms:performance.now()-t,depth:r[0].depth,count:r.length}};return {fast:await run(12),cached:await run(12),detailed:await run(18)}}""")
        assert timings["fast"]["count"]==timings["detailed"]["count"]==3
        assert timings["fast"]["depth"]==12 and timings["detailed"]["depth"]==18
        assert timings["cached"]["ms"]<100,timings
        print("ENGINE_LATENCY_BENCHMARK",json.dumps(timings),flush=True)
        page.locator("#depth").select_option("12");page.locator("#analyze").click()
        page.wait_for_function("document.querySelector('#sources').textContent.includes('Engine: 3 moves') && !document.querySelector('#sources').textContent.includes('loading')",timeout=120000)
        page.wait_for_function("!document.querySelector('#sources').textContent.includes('cross-evaluating') && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('partial results')",timeout=120000)
        assert 3<=page.locator("#recommendations article").count()<=6
        assert page.locator("#recommendations").inner_text().count("depth 12")>=3
        assert page.locator("#recommendations .move-name").count()==page.locator("#recommendations article").count()
        assert "PV:" not in page.locator("#recommendations").inner_text()
        assert page.locator("#recommendations .move-select").count()==page.locator("#recommendations article").count()
        print("COMPACT_MOVE_OPTIONS_PASS",flush=True)
        page.locator("#custom").fill("a8a1");page.locator("#add").click();assert "Illegal" in page.locator("#notice").inner_text() or "Invalid" in page.locator("#notice").inner_text()
        page.locator("#custom").fill("Nf6");page.locator("#add").click();assert "White to move" in page.locator("#turn").inner_text()
        page.locator("#back").click();assert page.get_by_role("button",name="Remove Nf6",exact=True).count()==1
        page.reload();page.wait_for_function("document.querySelectorAll('#board button').length===64");assert page.get_by_role("button",name="Remove Nf6",exact=True).count()==1
        page.set_viewport_size({"width":375,"height":812});assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        # Use a fresh context and dynamic legal Masters fixtures for both colours.
        import chess
        auto=browser.new_page(viewport={"width":1100,"height":900})
        auto_errors=[];auto.on("pageerror",lambda e:auto_errors.append(str(e)))
        from urllib.parse import urlparse,parse_qs
        def fixture(route):
            b=chess.Board(parse_qs(urlparse(route.request.url).query)["fen"][0])
            moves=sorted(m.uci() for m in b.legal_moves)[:3]
            route.fulfill(json={"white":50,"draws":40,"black":30,"moves":[{"uci":u,"white":10-i,"draws":8-i,"black":6-i} for i,u in enumerate(moves)]},headers={"Access-Control-Allow-Origin":"*"})
        auto.route("https://explorer.lichess.ovh/**",fixture)
        auto.goto(url+"?manual=1");auto.wait_for_function("document.querySelectorAll('#board button').length===64")
        auto.locator("#depth").select_option("12");auto.locator("#auto").check()
        auto.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=120000)
        auto.wait_for_function("document.querySelectorAll('#recommendations article').length>=3 && !document.querySelector('#sources').textContent.includes('cross-evaluating') && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('partial results')",timeout=120000)
        first=auto.locator("#history").inner_text()
        auto.locator("#another").click()
        auto.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move') && document.querySelector('#history').textContent!=="+json.dumps(first),timeout=120000)
        auto.locator("#cancel").click();auto.locator("#mark").click()
        assert "Unmark" in auto.locator("#mark").inner_text()
        auto.locator("#auto").uncheck();auto.locator("#color").select_option("black")
        assert "Your turn" in auto.locator("#role").inner_text()
        auto.locator("#custom").fill("Nf6");auto.locator("#add").click()
        assert "Opponent's turn" in auto.locator("#role").inner_text()
        auto.locator("#opponent-play").click()
        auto.wait_for_function("document.querySelector('#turn').textContent.startsWith('Black to move')",timeout=120000)
        assert not auto_errors,auto_errors
        auto.close()
        print("SEMI_AUTO_BOTH_COLORS_PASS",flush=True)
        page.unroute("https://explorer.lichess.ovh/**")
        result=page.evaluate("""async()=>{const {masters}=await import('./sources.mjs');try{const data=await masters(['e2e4','e7e5','g1f3','b8c6','b1c3','g8f6']);return {available:true,total:data.total,top:data.top.map(x=>x.uci)}}catch(e){return {available:false,error:e.message}}}""")
        print("LIVE_MASTERS_PROBE",json.dumps(result),flush=True)
        browser.close()
print("OPENING_BROWSER_PASS real local engine, mocked Masters union, custom legality, persistence and responsive layout")
