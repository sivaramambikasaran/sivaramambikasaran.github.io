"""Independent byte identity and real public browser smoke test."""
import hashlib, time, re
from pathlib import Path
from urllib.request import Request, urlopen
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BASE="https://sivaramambikasaran.com/chesslab/"
paths=["openings/"+p for p in ["index.html","studio.html","library.css","library.mjs","opening-roots.mjs","focus.css","monk.js","style.css","app.mjs","model.mjs","sources.mjs","analysis-cache.mjs","knowledge-pack.mjs","multi-db.mjs","notices.html","interchange.mjs","drill-core.mjs","drill.html","coverage-planner.mjs","board-input.mjs"]]
paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/"openings/vendor").iterdir()) if p.is_file()]
if (ROOT/"openings/packs").exists():paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/"openings/packs").iterdir()) if p.is_file()]
if (ROOT/"openings/databases").exists():paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/"openings/databases").iterdir()) if p.is_file()]
paths += ["v02/pieces/"+c+p+".svg" for c in "wb" for p in "KQRBNP"]
paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/"appearance").rglob("*")) if p.is_file()]
for attempt in range(12):
    failed=[]
    for path in paths:
        data=(ROOT/path).read_bytes()
        h=hashlib.sha256(data).hexdigest()
        try:
            with urlopen(Request(BASE+path+"?verify="+h[:16],headers={"Cache-Control":"no-cache","User-Agent":"ChessLab-beta-verification/1.0"}),timeout=20) as response:
                if response.status!=200 or response.read()!=data:failed.append(path)
        except Exception as e:failed.append(path+": "+str(e))
    if not failed:break
    print("LIVE_BYTES_RETRY",attempt+1,failed,flush=True)
    if attempt==11:raise SystemExit("Opening live asset mismatch")
    time.sleep(15)
print("OPENING_LIVE_BYTES_PASS",len(paths),"exact matches",flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport={"width":1100,"height":900})
    page.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(BASE+"openings/?beta=2&manual=1",wait_until="networkidle")
    page.wait_for_function("document.querySelectorAll('#board button').length===64")
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")== "dark"
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(20, 28, 27)"
    assert page.evaluate("getComputedStyle(document.querySelector('.recommendation-panel')).backgroundColor") == "rgb(32, 44, 41)"
    assert page.evaluate("getComputedStyle(document.querySelector('#board [data-square=h1]')).backgroundColor") == "rgb(231, 229, 203)"
    assert page.evaluate("getComputedStyle(document.querySelector('#board [data-square=a1]')).backgroundColor") == "rgb(121, 149, 129)"
    print("OPENING_DARK_THEME_PASS",flush=True)
    page.evaluate("""()=>{window.opponentOptionInsertions=0;const target=document.querySelector('#recommendations');const append=target.append.bind(target);target.append=(...nodes)=>{const owner=document.querySelector('#color').value;const turn=document.querySelector('#turn').textContent.toLowerCase();if(!turn.startsWith(owner+' to move'))window.opponentOptionInsertions+=nodes.length;return append(...nodes)}}""")
    page.locator("#color").select_option("black")
    page.locator(".settings summary").click()
    page.locator("#depth").select_option("12")
    page.locator("#analyze").click()
    page.wait_for_function("document.querySelector('#sources').textContent.includes('Engine: 3 moves') && /Masters: [0-9]+ games/.test(document.querySelector('#sources').textContent)",timeout=120000)
    page.wait_for_function("!document.querySelector('#sources').textContent.includes('cross-evaluating') && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('partial results')",timeout=120000)
    count=page.locator("#recommendations article").count()
    assert count==6,count
    report=page.locator("#sources").inner_text()
    assert "unavailable" not in report,report
    assert page.locator("[data-source=engine] .move-eval span").all_inner_texts()==["d12"]*3
    assert page.locator("[data-source=masters] .compact-wdl").count()==count-3
    assert page.locator("#recommendations .move-name").count()==page.locator("#recommendations article").count()
    assert "PV:" not in page.locator("#recommendations").inner_text()
    assert page.locator("#recommendations .move-select").count()==page.locator("#recommendations article").count()
    print("COMPACT_MOVE_OPTIONS_PASS",flush=True)
    page.locator("#color").select_option("white")
    page.locator("#analyze-position").click()
    page.wait_for_function("document.querySelectorAll('#recommendations [data-source=engine] article').length===3 && document.querySelectorAll('#recommendations [data-source=masters] article').length>0 && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('cross-evaluating')",timeout=120000)
    assert page.locator("#recommendation-heading").inner_text()=="Choose opponent reply"
    assert page.locator("#recommendations [data-source=masters] .move-select").first.is_enabled()
    assert page.locator("#recommendations [data-source=engine] article").first.is_visible() and page.locator("#recommendations [data-source=masters] article").first.is_visible()
    print("LIVE_OPPONENT_MANUAL_ANALYSIS_VISIBLE_PASS",flush=True)
    page.locator(".advanced-tools").evaluate("(e)=>e.open=true")
    page.locator(".custom-controls").evaluate("(e)=>e.open=true")
    page.locator("#custom").fill("Nf6");page.locator("#add").click()
    assert "White to move" in page.locator("#turn").inner_text()
    page.locator("#back").click()
    page.reload();page.wait_for_function("document.querySelectorAll('#board button').length===64")
    assert page.get_by_role("button",name="Remove Nf6",exact=True,include_hidden=True).count()==1
    page.set_viewport_size({"width":375,"height":812})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors,errors
    print("OPENING_LIVE_BROWSER_PASS",report,"union",count,flush=True)
    assert page.locator("#depth").input_value()=="12"
    page.evaluate("""()=>{window.opponentOptionInsertions=0;const target=document.querySelector('#recommendations');const append=target.append.bind(target);target.append=(...nodes)=>{const owner=document.querySelector('#color').value;const turn=document.querySelector('#turn').textContent.toLowerCase();if(!turn.startsWith(owner+' to move'))window.opponentOptionInsertions+=nodes.length;return append(...nodes)}}""")
    started=time.monotonic()
    page.locator("#auto").check()
    page.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=120000)
    print("LIVE_OPPONENT_REPLY_SECONDS",round(time.monotonic()-started,3),flush=True)
    page.wait_for_function("document.querySelectorAll('#recommendations article').length>=3 && !document.querySelector('#sources').textContent.includes('cross-evaluating') && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('partial results')",timeout=120000)
    first=page.locator("#history").inner_text()
    page.locator("#another").click()
    page.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move') && document.querySelector('#history').textContent!=="+repr(first),timeout=120000)
    page.locator(".settings").evaluate("(e)=>e.open=true")
    page.locator("#cancel").click()
    assert not errors,errors
    assert page.evaluate("window.opponentOptionInsertions")==0
    print("LIVE_OPPONENT_OPTIONS_NEVER_INSERTED_PASS",flush=True)
    print("OPENING_LIVE_SEMI_AUTO_PASS",flush=True)
    # Exact reported position: inspect actual upstream castling UCI and
    # validate the normalized response independently of the UI.
    incident=browser.new_page()
    incident.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
    incident.goto(BASE+"openings/?manual=1",wait_until="networkidle")
    incident.wait_for_function("document.querySelectorAll('#board button').length===64")
    for san in ["Bc5","Nxe5","Nxe5","d4","Bd6","dxe5","Bxe5","Bd3","Nf6","O-O"]:
        incident.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        incident.locator(".custom-controls").evaluate("(e)=>e.open=true")
        incident.locator("#custom").fill(san);incident.locator("#add").click()
    fen=incident.locator("#fen").text_content()
    assert fen=="r1bqk2r/pppp1ppp/5n2/4b3/4P3/2NB4/PPP2PPP/R1BQ1RK1 b kq - 3 8",fen
    raw=incident.evaluate("""async fen=>{const u=new URL('https://explorer.lichess.ovh/masters');u.searchParams.set('fen',fen);u.searchParams.set('moves','256');u.searchParams.set('topGames','0');const r=await fetch(u);if(!r.ok)throw Error('Masters '+r.status);return r.json()}""",fen)
    print("REPORTED_POSITION_RAW_MASTERS",[(m["uci"],m.get("san"),m["white"]+m["draws"]+m["black"]) for m in raw["moves"]],flush=True)
    parsed=incident.evaluate("""async raw=>{const {makeGame,parseMasters,PILOT}=await import('./model.mjs?v=horizon7');return parseMasters(raw,makeGame([...PILOT,'f8c5','f3e5','c6e5','d2d4','c5d6','d4e5','d6e5','f1d3','g8f6','e1g1']))}""",raw)
    print("REPORTED_POSITION_NORMALIZED_MASTERS",parsed["top"],flush=True)
    started=time.monotonic();incident.locator("#opponent-play").click()
    incident.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=120000)
    print("REPORTED_POSITION_LIVE_AUTO_REPLY",incident.locator("#last-reply").inner_text(),round(time.monotonic()-started,3),flush=True)
    assert "Engine + Masters union" in incident.locator("#last-reply").inner_text()
    # Disposable fresh browser context: do not touch any real user's saved data.
    manage=browser.new_page()
    manage.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
    manage.goto(BASE+"openings/?manual=1")
    manage.wait_for_function("document.querySelectorAll('#board button').length===64")
    for san in ["Nf6","Bb5"]:
        manage.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        manage.locator(".custom-controls").evaluate("(e)=>e.open=true")
        manage.locator("#custom").fill(san);manage.locator("#add").click()
    manage.locator("#pilot").evaluate("(e)=>e.click()")
    manage.locator(".saved-controls").evaluate("(e)=>e.open=true")
    manage.once("dialog",lambda d:d.accept())
    manage.get_by_role("button",name="Remove Nf6",exact=True).click()
    assert manage.get_by_role("button",name="Remove Nf6",exact=True).count()==0
    manage.locator(".advanced-tools").evaluate("(e)=>e.open=true")
    manage.locator(".manage-repertoire summary").click()
    manage.locator("#undo-edit").click()
    assert manage.get_by_role("button",name="Remove Nf6",exact=True).count()==1
    manage.once("dialog",lambda d:d.accept())
    manage.locator("#reset-current").click()
    manage.reload()
    manage.wait_for_function("document.querySelectorAll('#board button').length===64")
    assert not manage.locator("#auto").is_checked()
    assert manage.evaluate("Object.keys(JSON.parse(localStorage.getItem('chesslab-opening-studio-v1')).white).length")==0
    print("LIVE_REPERTOIRE_MANAGEMENT_PASS",flush=True)
    # Actual public creator, fresh context, no explicit Analyse or Play opponent.
    creator=browser.new_page(viewport={"width":1440,"height":900})
    creator_errors=[];creator.on("pageerror",lambda e:creator_errors.append(str(e)))
    creator.goto(BASE+"openings/studio.html?draft=1&root=start&manual=1")
    creator.wait_for_function("document.querySelectorAll('#board button').length===64")
    assert creator.locator("#auto-analyse").is_checked() and not creator.locator("#auto").is_checked()
    assert creator.locator("#analysis-mode").input_value()=="hybrid"
    assert creator.locator("input[id^=db-]:checked").evaluate_all("(a)=>a.map(x=>x.id)")==["db-masters"]
    def live_creator_ready(turn,plies):
        creator.wait_for_function("""()=>document.querySelectorAll('#recommendations [data-source=engine] article').length===3 && document.querySelectorAll('#recommendations [data-source=masters] article').length>0 && !/loading|cross-evaluating/.test(document.querySelector('#sources').textContent)""",timeout=120000)
        assert creator.locator("#turn").inner_text().startswith(turn)
        assert creator.locator("#horizon").inner_text().startswith(str(plies)+" plies")
        assert creator.locator("#recommendations [data-source=engine] article").first.is_visible()
        assert creator.locator("#recommendations [data-source=masters] article").first.is_visible()
    live_creator_ready("White to move",0)
    for sq in ("e2","e4"):creator.locator('#board [data-square="'+sq+'"]').click()
    live_creator_ready("Black to move",1)
    for sq in ("e7","e5"):creator.locator('#board [data-square="'+sq+'"]').click()
    live_creator_ready("White to move",2)
    assert not creator_errors,creator_errors
    creator.close()
    print("LIVE_CREATOR_DEFAULT_AUTO_ANALYSIS_BOTH_TURNS_PASS",flush=True)
    browser.close()
