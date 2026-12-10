"""Browser smoke tests, including all 200 offline reference lines."""
import functools, http.server, threading, json, os, sys
from urllib.parse import urlparse, parse_qs
import chess, chess.syzygy
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/"manifest.json").read_text())
strong_cache=manifest.get("replyPolicy")==2
# Legacy-corpus tests use the actual locally downloaded Syzygy data as a mock HTTP service.
tb=chess.syzygy.open_tablebase(sys.argv[1]) if len(sys.argv)>1 else None
Handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT.parent))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/kpkp/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":1280,"height":900})
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        unexpected=[]
        def tablebase(route):
            unexpected.append(route.request.url)
            if strong_cache or tb is None:
                route.abort();return
            board=chess.Board(parse_qs(urlparse(route.request.url).query)["fen"][0])
            moves=[]
            for m in list(board.legal_moves):
                san=board.san(m);board.push(m)
                mate=board.is_checkmate()
                v=-2 if mate else 0 if board.is_stalemate() or board.is_insufficient_material() else tb.probe_wdl(board)
                d=0 if mate or board.is_stalemate() or board.is_insufficient_material() else tb.probe_dtz(board)
                moves.append(dict(uci=m.uci(),san=san,category={-2:"loss",-1:"blessed-loss",0:"draw",1:"cursed-win",2:"win"}[v],dtz=d,checkmate=mate))
                board.pop()
            route.fulfill(status=200,content_type="application/json",body=json.dumps(dict(moves=moves)),headers={"Access-Control-Allow-Origin":"*"})
        page.route("https://tablebase.lichess.ovh/**",tablebase)
        page.goto(url);page.wait_for_function("positions.length===200 && !!choices && !busy")
        assert page.locator(".sq").count()==64
        assert page.locator("#board img.piece-art").count()==4
        page.wait_for_function("Array.from(document.querySelectorAll('#board img')).every(i=>i.complete && i.naturalWidth>0)")
        assert page.locator("#next").is_disabled()
        page.evaluate("""() => {let m=choices[0].m;click(m.f);click(m.to);if(pending.length){let x=pending.find(x=>x.promo===m.promo);pending=[];submit(x)}}""")
        page.wait_for_function("!busy && !!choices")
        assert page.locator("#next").is_disabled()
        assert page.locator("#history").inner_text().startswith("1.")
        assert page.locator("#fen").inner_text().split()[1]=="w"
        # Run all games through the actual training interface; strong-cache runs must not require the network.
        result=page.evaluate("""async () => {let n=0;for(let i=0;i<positions.length;i++){idx=i;reset(false,false);await prepare(epoch);for(let j=0;j<500&&!ended;j++){let m=choices?.[0]?.m;if(!m)throw Error(p.id+' no cached choice');submit(m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error(p.id+' unexpected remote branch')}if(!ended||!recorded||!store.reviews[p.id].success)throw Error(p.id+' incomplete');n++}return n}""")
        assert result==200
        if strong_cache:assert not unexpected,unexpected[:5]
        assert page.locator("#due").inner_text()=="0"
        page.reload();page.wait_for_function("positions.length===200 && !!choices && !busy")
        assert page.locator("#due").inner_text()=="0"
        page.locator("#theme").select_option("tempo");page.wait_for_function("!!choices && !busy")
        page.locator("#cycle").click();page.wait_for_function("!!choices && !busy")
        assert "0 / 40" in page.locator("#progress").inner_text()
        page.locator("#pause").click();assert page.locator("#pause").inner_text()=="Resume cycle"
        page.locator("#demo").click();page.locator("#step").click();assert page.locator("#history").inner_text().startswith("1.")
        page.set_viewport_size({"width":375,"height":812});assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=str(ROOT/"mobile-qa.png"),full_page=True)
        page.set_viewport_size({"width":1280,"height":900});page.screenshot(path=str(ROOT/"desktop-qa.png"),full_page=True)
        assert not errors,errors
        browser.close()
if tb:tb.close()
print("PASS: 200 full games, first-move guard, artwork, White orientation, storage, cycles and responsive layout; strong cache:",strong_cache)
