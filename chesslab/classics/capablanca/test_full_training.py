"""Full modern reference play and formal examination for all ten roots.
The native oracle independently verifies small-material outcomes; cached
seven-piece facts are source-provenanced, not a second native tablebase.
"""
import json,sys,time,functools,http.server,threading
from pathlib import Path
import chess,chess.syzygy
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];DIR=Path(__file__).parent
data=json.loads((DIR/"chapter1.json").read_text());p=json.loads((DIR/"reference-facts.json").read_text())
cached={**json.loads((DIR/"local-facts.json").read_text())["rows"],**p["native"],**p["service"]}
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
def absolute(tb,b):
    try:return tb.probe_wdl(b)*(1 if b.turn else -1)
    except chess.syzygy.MissingTableError:
        return -min(a[2] for a in cached[b.epd()])*(1 if b.turn else -1)
def best(tb,b,objective):
    a=[]
    for m in b.legal_moves:
        zero=b.is_zeroing(m);b.push(m)
        v=absolute(tb,b)
        dtz=(0 if zero or b.is_checkmate() else abs(tb.probe_dtz(b))) if v==2 else 0
        a.append((v,dtz,m.uci()));b.pop()
    return min((x for x in a if x[0]==objective),key=lambda x:(x[1],x[2]))[2]
with chess.syzygy.open_tablebase(sys.argv[1]) as tb,http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch();page=browser.new_page(viewport={"width":1440,"height":1000})
        remote=[];errors=[]
        page.on("request",lambda r:remote.append(r.url) if not r.url.startswith(url) else None)
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("https://tablebase.lichess.ovh/**",lambda r:r.abort())
        page.goto(url+"classics/capablanca/practice.html");page.wait_for_function("document.querySelectorAll('#board button').length===64")
        def wait():
            page.wait_for_function("['Your turn','Attempt finished','Exact lookup paused'].some(s=>document.querySelector('#turn').textContent.startsWith(s))")
            assert page.locator("#turn").inner_text()!="Exact lookup paused",page.locator("#status").inner_text()
        def move(u):
            page.locator('#board [data-square="'+u[:2]+'"]').click();page.locator('#board [data-square="'+u[2:4]+'"]').click()
            if len(u)==5:page.locator("#piece").select_option(u[4]);page.locator("#promote").click()
        all_times=[]
        for mode in ("practice","exam"):
            previous=page.evaluate("localStorage.getItem('chesslab-capablanca-practice-v1')")
            for r in data["records"][:10]:
                n=r["example"];page.locator("#example").select_option(r["id"]);page.locator("#mode").select_option(mode);page.locator("#full-ending").check();page.locator("#start").click()
                learner=chess.BLACK if n==5 else chess.WHITE;objective=0 if n==5 else 2
                reference={};b=chess.Board(r["fen"])
                for u in p["paths"].get(str(n),[]):
                    reference[b.epd()]=u;b.push_uci(u)
                count=0;times=[]
                while count<100:
                    wait()
                    if page.locator("#turn").inner_text()=="Attempt finished":break
                    b=chess.Board(page.locator("#board").get_attribute("data-fen"));assert b.turn==learner
                    assert absolute(tb,b)==objective,(n,b.fen())
                    if len(b.piece_map())>3:
                        assert b.epd() in reference,(n,b.fen())
                        u=reference[b.epd()]
                    else:u=best(tb,b,objective)
                    t=time.monotonic();move(u);wait();times.append(round(1000*(time.monotonic()-t),1));count+=1
                assert "Objective achieved." in page.locator("#report").inner_text(),(n,mode,count,page.locator("#status").inner_text())
                record=page.evaluate("mode=>JSON.parse(localStorage.getItem('chesslab-capablanca-'+mode+'-v1')).at(-1)",mode)
                assert record["success"] and not record["checkpoint"] and not record["abandoned"] and record["unassisted"]
                b=chess.Board(r["fen"])
                for san in record["moves"]:b.push_san(san)
                assert (b.is_checkmate() and n!=5) or (n==5 and b.is_game_over(claim_draw=True)),(n,b.fen())
                if mode=="exam":
                    assert page.evaluate("localStorage.getItem('chesslab-capablanca-practice-v1')")==previous
                all_times.extend(times)
                print("CAPABLANCA_FULL_TRAINING_PASS",n,mode,count,max(times,default=0),flush=True)
        # Full exam after deliberate error, then review first error.
        page.locator("#example").select_option(data["records"][5]["id"]);page.locator("#mode").select_option("exam");page.locator("#start").click();wait()
        start=chess.Board(page.locator("#board").get_attribute("data-fen"));wrong=None
        for m in start.legal_moves:
            start.push(m);v=absolute(tb,start);start.pop()
            if v==0:wrong=m.uci();break
        assert wrong and not page.locator("#hint").is_visible() and not page.locator("#explain").is_visible()
        move(wrong);wait()
        for _ in range(100):
            if page.locator("#turn").inner_text()=="Attempt finished":break
            b=chess.Board(page.locator("#board").get_attribute("data-fen"))
            move(best(tb,b,0));wait()
        assert "Objective not achieved." in page.locator("#report").inner_text()
        summary=page.evaluate("JSON.parse(localStorage.getItem('chesslab-capablanca-exam-v1')).at(-1)")
        assert summary["ledger"][0]["error"] and summary["ledger"][0]["after"]==0 and summary["result"]==0
        page.locator("#first-error").click();assert page.locator("#board").get_attribute("data-fen")==start.fen()
        assert not remote and not errors,(remote,errors)
        print("CAPABLANCA_FULL_EXAM_ERROR_REPLAY_PASS",wrong,flush=True)
        print("CAPABLANCA_ALL_TEN_PASS",json.dumps({"actions":len(all_times),"max_ms":max(all_times),"under100":sum(x<100 for x in all_times),"network":len(remote)}),flush=True)
        browser.close()
