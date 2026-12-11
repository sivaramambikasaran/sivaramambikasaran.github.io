"""Independent main-line recall for all 21 examples; no engine or network."""
import json,functools,http.server,threading
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];data=json.loads((Path(__file__).parent/"chapter1.json").read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844});errors=[];remote=[]
        page.on("pageerror",lambda e:errors.append(str(e)));page.on("request",lambda r:remote.append(r.url) if not r.url.startswith(url) else None)
        page.goto(url+"classics/capablanca/recall.html");page.wait_for_function("document.querySelectorAll('#board button').length===64")
        def move(m):
            u=m.uci();page.locator('#board [data-square="'+u[:2]+'"]').click();page.locator('#board [data-square="'+u[2:4]+'"]').click()
            if m.promotion:page.locator("#piece").select_option(u[4]);page.locator("#promote").click()
        for r in data["records"]:
            page.locator("#example").select_option(r["id"]);page.locator("#start").click()
            b=chess.Board(r["fen"])
            for san in r["line"]:
                m=b.parse_san(san)
                if b.turn:
                    page.wait_for_function("(fen)=>document.querySelector('#board').dataset.fen===fen&&document.querySelector('#turn').textContent.startsWith('Your turn')",arg=b.fen())
                    move(m)
                b.push(m)
            page.wait_for_function("document.querySelector('#turn').textContent==='Attempt finished'")
            assert "Recall completed." in page.locator("#report").inner_text(),r["id"]
            assert page.locator("#board").get_attribute("data-fen")==b.fen()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator("#review-line").click();assert page.locator("#turn").inner_text().startswith("Review 0")
        page.locator("#example").select_option(data["records"][0]["id"]);page.locator("#mode").select_option("exam");page.locator("#start").click()
        assert not page.locator("#hint").is_visible()
        b=chess.Board(data["records"][0]["fen"]);expected=b.parse_san(data["records"][0]["line"][0]);wrong=next(m for m in b.legal_moves if m!=expected);move(wrong)
        assert "does not imply a chess error" in page.locator("#status").inner_text()
        assert page.evaluate("JSON.parse(localStorage.getItem('chesslab-capablanca-recall-practice-v1')).length")==21
        assert not errors and not remote,(errors,remote)
        print("CAPABLANCA_RECALL_PASS 21 main lines, mobile, promotion, exam deviation, replay, isolated history",flush=True)
        browser.close()
