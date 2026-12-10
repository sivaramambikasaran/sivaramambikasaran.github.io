"""Browser integration tests on a real local HTTP origin."""
import contextlib, functools, http.server, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
Handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT.parent))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":1280,"height":900})
        errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
        page.goto(url);page.wait_for_url("**/v02/");assert page.locator(".sq").count()==64
        assert page.locator("#board img.piece-art").count()==3
        page.wait_for_function("Array.from(document.querySelectorAll('#board img.piece-art')).every(i=>i.complete && i.naturalWidth>0)")
        assert page.locator("#board img.piece-art").first.get_attribute("alt")==""
        assert page.locator("#due").inner_text()=="200"
        assert page.locator("#next").is_disabled()
        # Defensive lesson uses a white king, black pawn and actual White to move.
        view=page.evaluate("""() => {idx=POSITIONS.findIndex(a=>a.t===1&&a.pv.length>=5);reset();let m=C.best(s,T);return {fen:displayFEN(s),from:C.square(displaySquare(m.f)),to:C.square(displaySquare(m.to)),san:displaySAN(C.san(s,m))}}""")
        assert view["fen"].split()[1]=="w" and "p" in view["fen"].split()[0] and "P" not in view["fen"].split()[0]
        page.locator("#board img[src='pieces/bP.svg']").wait_for()
        page.locator("#board button[aria-label^='"+view["from"]+" ']").click()
        page.locator("#board button[aria-label^='"+view["to"]+"']").click()
        assert page.locator("#history").inner_text().startswith("1. "+view["san"])
        assert page.locator("#fen").inner_text().split()[1]=="w"
        assert page.locator("#next").is_disabled()
        # Correct first move in a multi-turn exercise must not record success.
        first=page.evaluate("""() => {idx=POSITIONS.findIndex(a=>a.pv.length>=5);reset();let id=p.id;let m=C.best(s,T);move(m);return {ended,recorded,playerMoves,history:history.length,reviewed:!!store.reviews[id]}}""")
        assert first=={"ended":False,"recorded":False,"playerMoves":1,"history":2,"reviewed":False},first
        assert page.locator("#next").is_disabled()
        assert "Your turn" in page.locator("#turnState").inner_text()
        assert page.locator("#history").inner_text()
        page.locator("#reset").click()
        # Play each position to its terminal state using the same table-optimal policy
        result=page.evaluate("""() => {let n=0; for(let i=0;i<POSITIONS.length;i++){idx=i;reset();if(displayFEN(s).split(" ")[1]!=="w")throw Error("not White to move");if(document.querySelector(".sq").getAttribute("aria-label").split(" ")[0]!=="a8")throw Error("wrong orientation");for(let j=0;j<220&&!ended;j++){let m=C.best(s,T);if(!m)throw Error("no move");move(m)}if(!ended||outcome!==(p.t?'draw':'win'))throw Error(p.id+' wrong outcome');n++}return n}""")
        assert result==200
        assert page.locator("#next").is_enabled()
        assert "Exercise complete!" in page.locator("#feedback").inner_text()
        assert page.locator("#due").inner_text()=="0"
        page.reload();assert page.locator("#due").inner_text()=="0"
        page.locator("#mode").select_option("due");assert "No positions" in page.locator("#objective").inner_text()
        page.locator("#mode").select_option("all");page.locator("#theme").select_option("tempo");page.locator("#startCycle").click()
        assert "0 / 50" in page.locator("#progress").inner_text()
        page.locator("#pause").click();assert page.locator("#pause").inner_text()=="Resume cycle"
        page.locator("#pause").click();assert page.locator("#pause").inner_text()=="Pause cycle"
        page.evaluate("idx=list.findIndex(a=>a.pv.length>=5);reset()")
        page.locator("#solution").click();assert page.locator("#step").is_visible()
        page.locator("#step").click();assert page.locator("#history").inner_text()
        assert page.locator("#next").is_disabled()
        # Compare rendered table with the current local tablebase at every ply,
        # including actual Black-to-move positions and defensive colour swap.
        for defender in (0,1):
            page.evaluate("(defender) => {list=POSITIONS;idx=list.findIndex(a=>a.t===defender&&a.pv.length>=5);reset()}",defender)
            page.locator("#solution").click()
            result=page.evaluate("""() => {
                let sides=new Set(),plies=0;
                function check(){let actual=Array.from($("alternatives").children,r=>[r.children[0].textContent,r.children[1].textContent,r.children[1].className]);
                    let expected=ended?[]:C.legal(s).map(m=>{let win=C.score(m.s,T)>1;return [displaySAN(C.san(s,m)),win?(p.t?"Black wins":"White wins"):"Draw",win===(C.score(s,T)>1)?"correct":"incorrect"]});
                    if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error(p.id+" stale solution table at "+displayFEN(s));
                    if(!ended)sides.add(displayFEN(s).split(" ")[1]);}
                check();while(!ended&&plies<500){$("step").click();plies++;check()}
                if(!ended||sides.size!==2||!$("step").hidden)throw Error("demo did not terminate");return plies;
            }""")
            assert result>=5
            page.locator("#reset").click()
            assert page.locator("#alternatives > div").count()==0
        page.locator("#solution").click()
        page.locator("#step").click()
        page.locator("#flip").click();assert page.locator(".sq").first.get_attribute("aria-label").startswith("h1")
        page.set_viewport_size({"width":375,"height":812})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(ROOT/"mobile-qa.png"),full_page=True)
        page.set_viewport_size({"width":1280,"height":900});page.screenshot(path=str(ROOT/"desktop-qa.png"),full_page=True)
        assert not errors,errors
        browser.close()
print("PASS: main URL redirect, first-move completion guard, 200 full games, local persistence, due review, fixed-set timer, demonstration, flip, responsive layout and no page errors.")
