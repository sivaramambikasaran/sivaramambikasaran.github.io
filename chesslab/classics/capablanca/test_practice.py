"""Play five local practice fixtures, independently choose Syzygy preserving moves,
check each computer reply, verify actual end result and isolated exam record."""
import functools,http.server,threading,json,sys,time
from pathlib import Path
import chess,chess.syzygy
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
def absolute(tb,b):
    return tb.probe_wdl(b)*(1 if b.turn else -1)
def best(tb,b,objective):
    scored=[]
    for m in b.legal_moves:
        zeroing=b.is_zeroing(m)
        b.push(m)
        w=absolute(tb,b)
        dtz=(0 if zeroing or b.is_checkmate() else abs(tb.probe_dtz(b))) if w==2 and len(b.piece_map())==3 else 0
        scored.append((w,dtz,m.uci()))
        b.pop()
    return min((x for x in scored if x[0]==objective),key=lambda x:(x[1],x[2]))[2]
with chess.syzygy.open_tablebase(sys.argv[1]) as tb,http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    root=f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":1280,"height":900})
        requests=[];errors=[]
        page.on("request",lambda r:requests.append(r.url) if not r.url.startswith(root) else None)
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(root+"classics/capablanca/practice.html")
        page.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert page.locator("#example option").count()==10
        for opt in [x for x in page.locator("#example option").evaluate_all("(a)=>a.map(x=>x.value)") if int(x[-3:]) in (1,2,4,5,6)]:
            page.locator("#example").select_option(opt);page.locator("#start").click()
            n=int(opt[-3:]);learner=chess.BLACK if n==5 else chess.WHITE;objective=0 if n==5 else 2
            count=0;times=[]
            while count<100:
                page.wait_for_function("document.querySelector('#turn').textContent.startsWith('Your turn')||document.querySelector('#turn').textContent==='Attempt finished'")
                if page.locator("#turn").inner_text()=="Attempt finished":break
                fen=page.locator("#board").get_attribute("data-fen");b=chess.Board(fen)
                assert b.turn==learner and absolute(tb,b)==objective,(opt,fen)
                u=best(tb,b,objective);started=time.monotonic()
                page.locator('#board [data-square="'+u[:2]+'"]').click()
                page.locator('#board [data-square="'+u[2:4]+'"]').click()
                if len(u)==5:
                    page.locator("#piece").select_option(u[4]);page.locator("#promote").click()
                page.wait_for_function("(fen)=>document.querySelector('#board').dataset.fen!==fen",arg=fen)
                page.wait_for_function("document.querySelector('#turn').textContent.startsWith('Your turn')||document.querySelector('#turn').textContent==='Attempt finished'")
                times.append(round(1000*(time.monotonic()-started),1));count+=1
            assert "Objective achieved." in page.locator("#report").inner_text(),(opt,count,page.locator("#status").inner_text())
            print("CAPABLANCA_PRACTICE_PASS",opt,count,"max_action_ms",max(times,default=0),flush=True)
        # A legal but outcome-changing move is played in examination, not rejected.
        page.locator('#review-line').click();assert page.locator('#turn').inner_text().startswith('Review 0')
        page.locator('#next').click();assert page.locator('#turn').inner_text().startswith('Review 1')
        page.locator("#example").select_option("CF1921-I-02-006");page.locator("#mode").select_option("exam");page.locator("#start").click()
        page.wait_for_function("document.querySelector('#turn').textContent.startsWith('Your turn')")
        assert not page.locator("#hint").is_visible()
        assert not page.locator("#explain").is_visible()
        b=chess.Board(page.locator("#board").get_attribute("data-fen"))
        wrong=None
        for m in b.legal_moves:
            b.push(m);v=absolute(tb,b);b.pop()
            if v==0:wrong=m.uci();break
        assert wrong
        page.locator('#board [data-square="'+wrong[:2]+'"]').click();page.locator('#board [data-square="'+wrong[2:4]+'"]').click()
        page.wait_for_function("document.querySelector('#moves').textContent.length>0")
        page.wait_for_function("document.querySelector('#turn').textContent.startsWith('Your turn')||document.querySelector('#turn').textContent==='Attempt finished'")
        if page.locator("#turn").inner_text()!="Attempt finished":
            page.once("dialog",lambda d:d.accept());page.locator("#abandon").click()
        assert not requests and not errors,(requests,errors)
        assert page.evaluate("JSON.parse(localStorage.getItem('chesslab-capablanca-practice-v1')).length")==5
        print("CAPABLANCA_EXAM_LEGAL_MISTAKE_PASS",wrong,flush=True)
        browser.close()
