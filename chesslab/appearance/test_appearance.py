"""Browser test of shared palette, contrast, art and persistence; no engine or provider needed."""
import functools,http.server,threading,sys,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/"appearance"
sets=["cburnett","merida","chessnut","mpchess","rhosgfx"]
palettes=["green","blue","wood","orange","magenta"]
contrasts=["high","medium","low"]
routes=["","v02/","kpkp/","openings/?manual=1","openings/drill.html","legacy.html","v02/lessons.html","openings/notices.html","appearance/credits.html","v02/pieces/credits.html"]
boards=["v02/","kpkp/","openings/?manual=1","openings/drill.html","legacy.html"]
def luminance(rgb):
    c=[v/255 for v in rgb]
    return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),c))
def ratio(a,b):
    rgb=lambda s:tuple(int(s[i:i+2],16) for i in (1,3,5))
    a,b=sorted([luminance(rgb(a)),luminance(rgb(b))])
    return (b+.05)/(a+.05)
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=sys.argv[1] if len(sys.argv)>1 else f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        ctx=browser.new_context(viewport={"width":390,"height":844})
        ctx.route("https://explorer.lichess.ovh/**",lambda r:r.abort())
        page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        def board_ready(p,route):
            if route=="openings/drill.html":p.locator("#drill-start").click()
            if route in boards:p.wait_for_function("document.querySelectorAll('#board button').length===64")
        def styles(p):
            return p.evaluate("""()=>{const s=getComputedStyle(document.documentElement);return Object.fromEntries(['bg','panel','deep','ink','muted','accent','board-light','board-dark'].map(k=>[k,s.getPropertyValue('--'+k).trim()]))}""")
        def wait_images(p,sel):
            p.wait_for_function("(sel)=>{const a=[...document.querySelectorAll(sel)];return a.length>0&&a.every(i=>i.complete&&i.naturalWidth>0)}",arg=sel)
        page.goto(base+"openings/?manual=1");board_ready(page,"openings/?manual=1")
        assert page.locator("#board").bounding_box()["y"]<240
        defaults=styles(page);assert defaults["board-light"]=="#e7e5cb" and defaults["board-dark"]=="#799581"
        page.evaluate("window.originalSquare=document.querySelector('#board button')")
        before=page.evaluate("Object.fromEntries(Object.entries(localStorage).filter(([k])=>k!=='chesslab-appearance-v1'))")
        assert page.locator(".cl-appearance-dialog").count()==0
        page.locator(".cl-appearance-trigger").click()
        assert page.locator(".cl-appearance-dialog").is_visible()
        for site in palettes:
            page.locator("#cl-appearance-site").select_option(site)
            for level in contrasts:
                page.locator("#cl-appearance-contrast").select_option(level)
                for board in palettes:
                    page.locator("#cl-appearance-board").select_option(board)
                    s=styles(page)
                    for fg in ["ink","muted","accent"]:
                        for bg in ["bg","panel","deep"]:assert ratio(s[fg],s[bg])>=4.5,(site,level,fg,bg,s)
                    assert s["board-light"]!=s["board-dark"]
                    assert page.evaluate("getComputedStyle(document.querySelector('#board .light')).backgroundColor===getComputedStyle(document.querySelector('.cl-preview .light')).backgroundColor")
                    assert page.evaluate("getComputedStyle(document.querySelector('#board .dark')).backgroundColor===getComputedStyle(document.querySelector('.cl-preview .dark')).backgroundColor")
        for piece in sets:
            page.locator("#cl-appearance-pieces").select_option(piece)
            wait_images(page,".cl-preview img")
            assert page.locator(".cl-preview img").count()==12
            for src in page.locator(".cl-preview img").evaluate_all("(a)=>a.map(i=>i.src)"):
                assert ("/v02/pieces/" if piece=="cburnett" else "/appearance/pieces/"+piece+"/") in src
        page.locator("#cl-appearance-site").select_option("wood")
        page.locator("#cl-appearance-board").select_option("magenta")
        page.locator("#cl-appearance-contrast").select_option("high")
        page.locator("#cl-appearance-pieces").select_option("merida")
        page.get_by_role("button",name="Done",exact=True).click()
        assert page.evaluate("window.originalSquare===document.querySelector('#board button')")
        assert page.evaluate("Object.fromEntries(Object.entries(localStorage).filter(([k])=>k!=='chesslab-appearance-v1'))")==before
        chosen=styles(page);expected={"board":"magenta","site":"wood","contrast":"high","pieces":"merida"}
        assert page.evaluate("ChessLabAppearance.get()")==expected
        for route in routes:
            page.goto(base+route);board_ready(page,route)
            page.wait_for_selector(".cl-appearance-trigger")
            assert page.evaluate("ChessLabAppearance.get()")==expected,route
            assert styles(page)==chosen,route
            if route=="kpkp/":
                assert page.evaluate("getComputedStyle(document.querySelector('.promotion-options button')).backgroundColor===getComputedStyle(document.querySelector('#board .light')).backgroundColor")
            if route in boards:
                wait_images(page,"#board img")
                assert all("/appearance/pieces/merida/" in s for s in page.locator("#board img").evaluate_all("(a)=>a.map(i=>i.src)")),route
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),route
        page.goto(base+"openings/?manual=1");board_ready(page,"openings/?manual=1")
        other=ctx.new_page();other.goto(base+"v02/");board_ready(other,"v02/")
        other.locator(".cl-appearance-trigger").click();other.locator("#cl-appearance-pieces").select_option("chessnut")
        page.wait_for_function("document.documentElement.dataset.clPieces==='chessnut'")
        wait_images(page,"#board img")
        assert page.locator("#board img").evaluate_all("(a)=>a.every(i=>i.src.includes('/pieces/chessnut/'))")
        other.get_by_role("button",name="Restore defaults").click()
        page.wait_for_function("document.documentElement.dataset.clPieces==='cburnett'")
        assert styles(page)==defaults
        other.get_by_role("button",name="Done",exact=True).click()
        page.locator(".cl-appearance-trigger").click()
        page.screenshot(path=str(ROOT/"appearance-mobile-qa.png"))
        page.keyboard.press("Escape")
        assert not page.locator(".cl-appearance-dialog").is_visible()
        page.set_viewport_size({"width":1440,"height":1000})
        page.locator(".cl-appearance-trigger").click()
        page.screenshot(path=str(ROOT/"appearance-desktop-qa.png"))
        assert not errors,errors
        print("APPEARANCE_PASS 75 board/site/contrast combinations, 60 decoded SVGs, 10 routes, cross-tab sync/reset, mobile/desktop dialog",flush=True)
        browser.close()
