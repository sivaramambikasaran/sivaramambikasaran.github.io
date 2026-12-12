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
        page.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        url=f"http://127.0.0.1:{server.server_port}/openings/"
        mock={"white":50,"draws":40,"black":30,"moves":[{"uci":"g8f6","white":20,"draws":20,"black":20},{"uci":"f8c5","white":10,"draws":10,"black":10},{"uci":"f8b4","white":5,"draws":5,"black":5}]}
        page.route("https://explorer.lichess.ovh/**",lambda route:route.fulfill(json=mock,headers={"Access-Control-Allow-Origin":"*"}))
        page.goto(url+"?manual=1");page.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")== "dark"
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(20, 28, 27)"
        assert page.evaluate("getComputedStyle(document.querySelector('.recommendation-panel')).backgroundColor") == "rgb(32, 44, 41)"
        assert page.evaluate("getComputedStyle(document.querySelector('#board [data-square=h1]')).backgroundColor") == "rgb(231, 229, 203)"
        assert page.evaluate("getComputedStyle(document.querySelector('#board [data-square=a1]')).backgroundColor") == "rgb(121, 149, 129)"
        print("OPENING_DARK_THEME_PASS",flush=True)
        assert page.locator("#depth").input_value()=="12"
        timings=page.evaluate("""async()=>{const {analyze}=await import('./sources.mjs?v=multi14');const p=['e2e4','e7e5','g1f3','b8c6','b1c3'];const run=async(depth)=>{const t=performance.now(),r=await analyze(p,{depth});return {ms:performance.now()-t,depth:r[0].depth,count:r.length}};return {fast:await run(12),cached:await run(12),detailed:await run(18)}}""")
        assert timings["fast"]["count"]==timings["detailed"]["count"]==3
        assert timings["fast"]["depth"]==12 and timings["detailed"]["depth"]==18
        assert timings["cached"]["ms"]<100,timings
        print("ENGINE_LATENCY_BENCHMARK",json.dumps(timings),flush=True)
        page.wait_for_function("""async()=>{const {readEngine}=await import('./analysis-cache.mjs?v=realtime6');return !!await readEngine(JSON.stringify(['stockfish-19-lite-single-19.0.1',['e2e4','e7e5','g1f3','b8c6','b1c3'],12,[]]))}""")
        page.reload();page.wait_for_function("document.querySelectorAll('#board button').length===64")
        persisted=page.evaluate("""async()=>{const {analyze}=await import('./sources.mjs?v=multi14');const Original=window.Worker;window.Worker=function(){throw Error('Worker must not start on cache hit')};try{const t=performance.now(),r=await analyze(['e2e4','e7e5','g1f3','b8c6','b1c3'],{depth:12});return {ms:performance.now()-t,count:r.length}}finally{window.Worker=Original}}""")
        assert persisted["count"]==3,persisted
        print("PERSISTENT_ENGINE_CACHE_PASS",json.dumps(persisted),flush=True)
        page.evaluate("""()=>{window.opponentOptionInsertions=0;const target=document.querySelector('#recommendations');const append=target.append.bind(target);target.append=(...nodes)=>{const owner=document.querySelector('#color').value;const turn=document.querySelector('#turn').textContent.toLowerCase();if(!turn.startsWith(owner+' to move'))window.opponentOptionInsertions+=nodes.length;return append(...nodes)}}""")
        # The pilot starts on Black's turn. Test recommendation cards as Black's own choices.
        page.locator("#color").select_option("black")
        page.locator(".settings summary").click();page.locator("#depth").select_option("12");page.locator("#analyze").click()
        page.wait_for_function("document.querySelector('#sources').textContent.includes('Engine: 3 moves') && !document.querySelector('#sources').textContent.includes('loading')",timeout=120000)
        page.wait_for_function("!document.querySelector('#sources').textContent.includes('cross-evaluating') && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('partial results')",timeout=120000)
        assert page.locator("#recommendations article").count()==6
        # Fixed desktop workspace: board and both primary source slots are
        # fully visible, separate from the scrollable variation/tools column.
        geometry=page.evaluate("""()=>{const r=s=>{const e=document.querySelector(s),b=e.getBoundingClientRect();return {x:b.x,y:b.y,w:b.width,h:b.height,bottom:b.bottom,scroll:e.scrollTop,overflow:getComputedStyle(e).overflowY}};return {board:r('#board'),panel:r('#workspace-board'),engine:r('#recommendations [data-source=engine]'),masters:r('#recommendations [data-source=masters]'),variation:r('#workspace-variation'),save:r('#course-save'),assign:r('#course-assign'),viewport:innerHeight}}""")
        assert geometry["board"]["bottom"]<=geometry["viewport"]+1,geometry
        assert abs(geometry["board"]["w"]-geometry["board"]["h"])<=1,geometry
        assert geometry["panel"]["overflow"]=="visible" and geometry["panel"]["scroll"]==0,geometry
        assert geometry["engine"]["bottom"]<=geometry["masters"]["y"]+1 and geometry["masters"]["bottom"]<=geometry["viewport"]+1,geometry
        assert geometry["variation"]["x"]>geometry["board"]["x"] and geometry["assign"]["y"]<geometry["viewport"],geometry
        print("FIXED_STUDIO_SLOTS_PASS",geometry,flush=True)

        assert page.locator("[data-source=engine] .move-eval span").all_inner_texts()==["d12"]*3
        assert page.locator("[data-source=masters] .compact-wdl").count()==3
        assert page.locator("[data-source=engine] .compact-pv").count()==3
        assert page.locator("[data-source=engine]").bounding_box()["height"]<200
        assert page.locator("[data-source=masters]").bounding_box()["height"]<220
        assert all(x["height"]<=55 for x in page.locator("#recommendations article").evaluate_all("(rows)=>rows.map(r=>({height:r.getBoundingClientRect().height}))"))
        assert page.locator("#recommendations .move-name").count()==page.locator("#recommendations article").count()
        assert "PV:" not in page.locator("#recommendations").inner_text()
        assert page.locator("#recommendations .move-select").count()==page.locator("#recommendations article").count()
        print("COMPACT_MOVE_OPTIONS_PASS",flush=True)
        page.locator("#color").select_option("white")
        page.locator("#analyze-position").click()
        page.wait_for_function("document.querySelector('#sources').textContent.includes('Engine: 3 moves') && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('cross-evaluating')",timeout=120000)
        assert page.locator("#recommendations [data-source=engine] article").first.is_visible() and page.locator("#recommendations [data-source=masters] article").first.is_visible()
        assert page.locator("#recommendations [data-source=engine] article").count()==3
        assert page.locator("#recommendations [data-source=masters] article").count()==3
        assert page.locator("#recommendation-heading").inner_text()=="Choose opponent reply"
        assert page.locator("#recommendations [data-uci=g8f6] .move-select").last.is_enabled()
        page.locator("#recommendations [data-source=masters] [data-uci=g8f6] .move-select").click()
        assert "White to move" in page.locator("#turn").inner_text()
        assert page.locator("#history").inner_text().endswith("Nf6")
        assert page.locator("#recommendations article").count()==0
        page.locator("#back").click()
        assert "Black to move" in page.locator("#turn").inner_text()
        print("OPPONENT_MANUAL_ANALYSIS_VISIBLE_AND_PLAYABLE_PASS",flush=True)
        page.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        page.locator(".custom-controls").evaluate("(e)=>e.open=true")
        page.locator("#custom").fill("a8a1");page.locator("#add").click();assert "Illegal" in page.locator("#notice").inner_text() or "Invalid" in page.locator("#notice").inner_text()
        page.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        page.locator(".custom-controls").evaluate("(e)=>e.open=true")
        page.locator("#custom").fill("Nf6");page.locator("#add").click();assert "White to move" in page.locator("#turn").inner_text()
        page.locator("#back").click();assert page.get_by_role("button",name="Remove Nf6",exact=True,include_hidden=True).count()==1
        page.reload();page.wait_for_function("document.querySelectorAll('#board button').length===64");assert page.get_by_role("button",name="Remove Nf6",exact=True,include_hidden=True).count()==1
        page.set_viewport_size({"width":375,"height":812});assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        # Use a fresh context and dynamic legal Masters fixtures for both colours.
        import chess
        auto=browser.new_page(viewport={"width":1100,"height":900})
        auto.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        auto_errors=[];auto.on("pageerror",lambda e:auto_errors.append(str(e)))
        from urllib.parse import urlparse,parse_qs
        def fixture(route):
            b=chess.Board(parse_qs(urlparse(route.request.url).query)["fen"][0])
            moves=sorted(m.uci() for m in b.legal_moves)[:3]
            route.fulfill(json={"white":50,"draws":40,"black":30,"moves":[{"uci":u,"white":10-i,"draws":8-i,"black":6-i} for i,u in enumerate(moves)]},headers={"Access-Control-Allow-Origin":"*"})
        auto.route("https://explorer.lichess.ovh/**",fixture)
        auto.goto(url+"?manual=1");auto.wait_for_function("document.querySelectorAll('#board button').length===64")
        auto.evaluate("""()=>{window.opponentOptionInsertions=0;const target=document.querySelector('#recommendations');const append=target.append.bind(target);target.append=(...nodes)=>{const owner=document.querySelector('#color').value;const turn=document.querySelector('#turn').textContent.toLowerCase();if(!turn.startsWith(owner+' to move'))window.opponentOptionInsertions+=nodes.length;return append(...nodes)}}""")
        auto.locator(".settings summary").click();auto.locator("#depth").select_option("12");auto.locator("#auto").check()
        auto.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=120000)
        auto.wait_for_function("document.querySelectorAll('#recommendations article').length>=3 && !document.querySelector('#sources').textContent.includes('cross-evaluating') && !document.querySelector('#sources').textContent.includes('loading') && !document.querySelector('#sources').textContent.includes('partial results')",timeout=120000)
        first=auto.locator("#history").inner_text()
        auto.locator("#another").click()
        auto.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move') && document.querySelector('#history').textContent!=="+json.dumps(first),timeout=120000)
        auto.locator("#cancel").click();auto.locator("#mark").click()
        assert "Unmark" in auto.locator("#mark").inner_text()
        auto.locator("#auto").uncheck();auto.locator("#color").select_option("black")
        assert "Your turn" in auto.locator("#role").inner_text()
        auto.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        auto.locator(".custom-controls").evaluate("(e)=>e.open=true")
        auto.locator("#custom").fill("Nf6");auto.locator("#add").click()
        assert "Opponent's turn" in auto.locator("#role").inner_text()
        auto.locator("#opponent-play").click()
        auto.wait_for_function("document.querySelector('#turn').textContent.startsWith('Black to move')",timeout=120000)
        assert auto.evaluate("window.opponentOptionInsertions")==0
        assert not auto_errors,auto_errors
        print("OPPONENT_OPTIONS_NEVER_INSERTED_BOTH_COLORS_PASS",flush=True)
        auto.close()
        print("SEMI_AUTO_BOTH_COLORS_PASS",flush=True)
        # Reproduce the reported 8.O-O position; use real Stockfish with
        # Lichess-style castling alias and verify the actual automatic reply.
        incident=browser.new_page()
        incident.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        incident.goto(url+"?manual=1");incident.wait_for_function("document.querySelectorAll('#board button').length===64")
        for san in ["Bc5","Nxe5","Nxe5","d4","Bd6","dxe5","Bxe5","Bd3","Nf6","O-O"]:
            incident.locator(".advanced-tools").evaluate("(e)=>e.open=true")
            incident.locator(".custom-controls").evaluate("(e)=>e.open=true")
            incident.locator("#custom").fill(san);incident.locator("#add").click()
        assert incident.locator("#fen").text_content()=="r1bqk2r/pppp1ppp/5n2/4b3/4P3/2NB4/PPP2PPP/R1BQ1RK1 b kq - 3 8"
        incident.route("https://explorer.lichess.ovh/**",lambda route:route.fulfill(json={"white":20,"draws":20,"black":20,"moves":[{"uci":"e8h8","white":8,"draws":8,"black":8},{"uci":"d7d6","white":3,"draws":3,"black":3}]},headers={"Access-Control-Allow-Origin":"*"}))
        incident.locator(".settings summary").click();incident.locator("#opponent-mode").select_option("masters")
        incident.locator("#opponent-play").click()
        incident.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=120000)
        assert "O-O" in incident.locator("#last-reply").inner_text() and "Engine + Masters union" in incident.locator("#last-reply").inner_text()
        incident.close()
        print("REPORTED_CASTLING_AUTO_REPLY_PASS",flush=True)
        # A failed provider must never leave the opponent turn stalled.
        fail=browser.new_page()
        fail.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        fail.route("https://explorer.lichess.ovh/**",lambda route:route.fulfill(status=503,body="unavailable",headers={"Access-Control-Allow-Origin":"*"}))
        fail.goto(url+"?manual=1");fail.wait_for_function("document.querySelectorAll('#board button').length===64")
        fail.locator("#opponent-play").click()
        fail.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=120000)
        assert "Engine-only fallback" in fail.locator("#last-reply").inner_text()
        known=fail.evaluate("JSON.parse(localStorage.getItem('chesslab-opening-study-v1')||'{\"white\":{\"known\":{}}}').white.known")
        assert not known,known
        fail.close()
        print("MASTERS_FAILURE_AUTO_FALLBACK_PASS",flush=True)
        # A never-resolving provider is cut off by the opponent lookup budget.
        slow=browser.new_page()
        slow.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        slow.add_init_script("""const original=window.fetch;window.fetch=(url,opts)=>String(url).includes('explorer.lichess.ovh')?new Promise((resolve,reject)=>opts.signal.addEventListener('abort',()=>reject(new DOMException('Cancelled','AbortError')),{once:true})):original(url,opts);""")
        slow.goto(url+"?manual=1");slow.wait_for_function("document.querySelectorAll('#board button').length===64")
        import time
        slow.evaluate("""()=>{window.opponentOptionInsertions=0;const target=document.querySelector('#recommendations');const append=target.append.bind(target);target.append=(...nodes)=>{const owner=document.querySelector('#color').value;const turn=document.querySelector('#turn').textContent.toLowerCase();if(!turn.startsWith(owner+' to move'))window.opponentOptionInsertions+=nodes.length;return append(...nodes)}}""")
        started=time.monotonic();slow.locator("#opponent-play").click()
        slow.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')",timeout=120000)
        elapsed=time.monotonic()-started
        assert elapsed<8,elapsed
        assert "Engine-only fallback" in slow.locator("#last-reply").inner_text()
        assert slow.evaluate("window.opponentOptionInsertions")==0
        print("OPPONENT_OPTIONS_HIDDEN_ON_TIMEOUT_PASS",flush=True)
        print("MASTERS_TIMEOUT_AUTO_FALLBACK_PASS",round(elapsed,3),flush=True)
        slow.close()
        boundary=browser.new_page(viewport={"width":390,"height":844})
        boundary.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        boundary.goto(url+"?manual=1");boundary.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert boundary.locator("#board").bounding_box()["y"]<240
        b=chess.Board()
        for u in ["e2e4","e7e5","g1f3","b8c6","b1c3"]:b.push_uci(u)
        for i in range(31):
            m=None
            # Avoid terminal states and repetitions when selecting fixture moves.
            for candidate in sorted(b.legal_moves,key=lambda m:m.uci()):
                t=b.copy();t.push(candidate)
                if not t.is_game_over() and not t.is_repetition(2):m=candidate;break
            assert m is not None
            boundary.locator(".advanced-tools").evaluate("(e)=>e.open=true")
            boundary.locator(".custom-controls").evaluate("(e)=>e.open=true")
            boundary.locator("#custom").fill(m.uci());boundary.locator("#add").click();b.push(m)
        assert len(b.move_stack)==36
        assert boundary.locator("#horizon").inner_text()=="36 plies"
        assert not boundary.locator("#add").is_disabled() and not boundary.locator("#analyze").is_disabled()
        assert boundary.locator("#board button:disabled").count()==0
        boundary.locator("#back").click()
        assert not boundary.locator("#add").is_disabled()
        boundary.close()
        print("UNLIMITED_MOBILE_LINE_PASS",flush=True)
        # Synthetic pack fixture tests plumbing only; actual generated pack requires separate audit.
        packpage=browser.new_page()
        packpage.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        packpage.goto(url+"?manual=1")
        packpage.wait_for_function("document.querySelectorAll('#board button').length===64")
        packpage.evaluate("""async()=>{const {installPack}=await import('./knowledge-pack.mjs?v=pack11');const {makeGame,identity,PILOT}=await import('./model.mjs?v=horizon7');const engine=['g8f6','f8c5','f8b4'].map((uci,i)=>({uci,rank:i+1,depth:24,kind:'cp',value:0,pv:[uci],version:'Stockfish 17.1'}));await installPack({schema:1,opening:'Three Knights',root:PILOT,maxPly:30,depth:24,count:1,source:'Lichess Broadcast',license:'CC BY-SA 4.0',ratingFilter:'Both recorded Elo >= 2200',engineSha256:'a'.repeat(64),months:[{url:'https://database.lichess.org/broadcast/lichess_db_broadcast_2025-01.pgn.zst',sha256:'b'.repeat(64)}],entries:[{key:identity(makeGame(PILOT)),path:PILOT,engine,broadcast:[{uci:'g8f6',white:1,draws:2,black:1}]}]});document.querySelector('#db-masters').checked=false;document.querySelector('#db-broadcast').checked=true;document.querySelector('#db-broadcast').dispatchEvent(new Event('change'))}""")
        external=[];packpage.route("https://explorer.lichess.ovh/**",lambda route:(external.append(route.request.url),route.abort()))
        duration=packpage.evaluate("""async()=>{const t=performance.now();document.querySelector('#opponent-play').click();while(!document.querySelector('#turn').textContent.startsWith('White to move'))await new Promise(r=>setTimeout(r,1));return performance.now()-t}""")
        assert "Engine + Broadcast 2200+ union" in packpage.locator("#last-reply").inner_text()
        assert not external,external
        assert duration<100,duration
        print("SYNTHETIC_PACK_REPLY_PASS_MS",duration,flush=True)
        packpage.reload()
        packpage.wait_for_function("document.querySelector('#pack-status').textContent.includes('saved locally')")
        packpage.close()
        manage=browser.new_page(viewport={"width":390,"height":844})
        manage.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'hybrid',ids:['masters'],verify:true}))""")
        manage.goto(url+"?manual=1");manage.wait_for_function("document.querySelectorAll('#board button').length===64")
        def move(s):
            manage.locator(".advanced-tools").evaluate("(e)=>e.open=true")
            manage.locator(".custom-controls").evaluate("(e)=>e.open=true")
            manage.locator("#custom").fill(s);manage.locator("#add").click()
        move("Nf6");move("Bb5");manage.locator("#mark").click()
        manage.locator("#pilot").evaluate("(e)=>e.click()");move("Bc5");move("Bb5")
        manage.locator("#color").select_option("black");move("Nf6")
        manage.locator("#color").select_option("white")
        manage.locator(".saved-controls").evaluate("(e)=>e.open=true")
        manage.locator(".repertoire-paths").evaluate("(e)=>e.open=true")
        original=manage.evaluate("localStorage.getItem('chesslab-opening-studio-v1')")
        manage.once("dialog",lambda d:d.dismiss())
        manage.get_by_role("button",name="Remove Nf6",exact=True).click()
        assert manage.evaluate("localStorage.getItem('chesslab-opening-studio-v1')")==original
        manage.once("dialog",lambda d:d.accept())
        manage.get_by_role("button",name="Remove Nf6",exact=True).click()
        assert manage.get_by_role("button",name="Remove Nf6",exact=True).count()==0
        assert manage.get_by_role("button",name="Remove Bc5",exact=True).count()==1
        manage.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        manage.locator(".manage-repertoire summary").click()
        manage.locator("#undo-edit").click()
        assert manage.get_by_role("button",name="Remove Nf6",exact=True).count()==1
        manage.wait_for_function("document.querySelectorAll('.delete-branch').length>0")
        manage.once("dialog",lambda d:d.accept())
        manage.get_by_role("button",name="Delete variation 3... Nf6",exact=True).click()
        assert manage.get_by_role("button",name="Remove Nf6",exact=True).count()==0
        manage.once("dialog",lambda d:d.accept())
        manage.locator("#reset-current").click()
        data=manage.evaluate("JSON.parse(localStorage.getItem('chesslab-opening-studio-v1'))")
        assert data["white"]=={} and data["black"]
        manage.reload();manage.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert not manage.locator("#auto").is_checked()
        manage.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        manage.locator(".manage-repertoire summary").click()
        manage.once("dialog",lambda d:d.accept())
        manage.locator("#reset-both").click()
        data=manage.evaluate("JSON.parse(localStorage.getItem('chesslab-opening-studio-v1'))")
        assert data["white"]==data["black"]=={}
        assert manage.evaluate("document.documentElement.scrollWidth<=innerWidth")
        manage.close()
        print("REPERTOIRE_DELETE_RESET_UNDO_PASS",flush=True)
        # Default Masters-only with two independent mocked databases; forbid engine workers.
        multi=browser.new_page()
        multi.add_init_script("""window.Worker=function(){throw Error('Stockfish must not run in Masters-only')};localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'masters',ids:['masters','classic'],verify:false}))""")
        multi.route("https://explorer.lichess.ovh/**",fixture)
        def classic_fixture(route):
            b=chess.Board(parse_qs(urlparse(route.request.url).query)["fen"][0])
            moves=sorted(m.uci() for m in b.legal_moves)[3:6]
            route.fulfill(json={"white":50,"draws":40,"black":30,"moves":[{"uci":u,"white":10-i,"draws":8-i,"black":6-i} for i,u in enumerate(moves)]},headers={"Access-Control-Allow-Origin":"*"})
        multi.route("https://classicchess.com/api/v1/opening-explorer/**",classic_fixture)
        multi.goto(url+"?manual=1");multi.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert not multi.locator(".database-settings").evaluate("(e)=>e.open")
        assert not multi.locator(".custom-controls").evaluate("(e)=>e.open")
        multi.evaluate("window.firstSquare=document.querySelector('#board button');window.frame=document.querySelector('.suggestion-frame');window.startUrl=location.href")
        multi.locator("#color").select_option("black");multi.locator(".settings summary").click();multi.locator("#analyze").click()
        multi.wait_for_function("document.querySelectorAll('#recommendations .move-option').length===6")
        assert multi.locator(".database-group").count()==2
        assert multi.locator("#analysis-mode").input_value()=="masters"
        multi.locator("#color").select_option("white");multi.locator("#opponent-play").click()
        multi.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')")
        assert "Masters + Classic Chess union" in multi.locator("#last-reply").inner_text()
        for i in range(5):
            old=multi.locator("#history").inner_text();multi.locator("#another").click()
            multi.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move') && document.querySelector('#history').textContent!=="+json.dumps(old),timeout=15000)
        saved=multi.evaluate("Object.values(JSON.parse(localStorage.getItem('chesslab-opening-studio-v1')).white).map(x=>x.length)")
        assert max(saved)==6,saved
        assert multi.evaluate("window.firstSquare===document.querySelector('#board button') && window.frame===document.querySelector('.suggestion-frame') && location.href===window.startUrl")
        # Manual mode deliberately clears recommendations after the opponent reply.
        assert not multi.locator("#auto").is_checked()
        multi.locator("#analyze").click()
        multi.wait_for_function("document.querySelectorAll('#recommendations .database-group').length===2")
        assert multi.locator("#recommendations .database-group").evaluate_all("(groups)=>groups.every(e=>parseFloat(getComputedStyle(e).borderTopWidth)>0 && parseFloat(getComputedStyle(e).borderBottomWidth)>0)")
        assert multi.locator("[data-source=masters]").count()==1 and multi.locator("[data-source=classic]").count()==1
        print("STABLE_BOARD_AND_SUGGESTION_FRAME_PASS",flush=True)
        print("MULTI_DATABASE_OPPONENT_ALL_SIX_PASS",flush=True)
        multi.locator("#color").select_option("black")
        multi.locator("#analysis-mode").select_option("engine")
        assert multi.locator("#db-masters").is_disabled()
        multi.locator("#analysis-mode").select_option("safeguard")
        assert multi.locator("#db-masters").is_enabled()
        multi.locator("#analysis-mode").select_option("hybrid")
        multi.locator("#analysis-mode").select_option("masters")
        multi.close()
        print("MULTI_DATABASE_MASTERS_ONLY_PASS",flush=True)
        # Screen geometry, not just node identity: sample every animation frame through
        # real board clicks, a delayed opponent reply and independently delayed owner lists.
        import time
        for width,height in [(1440,1000),(1024,768),(390,844),(375,667)]:
            geo=browser.new_page(viewport={"width":width,"height":height})
            geo.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'masters',ids:['masters','classic'],verify:false}));window.Worker=function(){throw Error('Unexpected engine worker')}""")
            def delayed_master(route):
                time.sleep(.15)
                fixture(route)
            def delayed_classic(route):
                time.sleep(.22)
                classic_fixture(route)
            geo.route("https://explorer.lichess.ovh/**",delayed_master)
            geo.route("https://classicchess.com/api/v1/opening-explorer/**",delayed_classic)
            geo.goto(url+"?manual=1")
            geo.wait_for_function("document.querySelectorAll('#board button').length===64")
            geo.locator("#color").select_option("black")
            geo.locator("#auto").check()
            geo.wait_for_function("document.querySelectorAll('#recommendations .move-option').length===6")
            if width<=760:
                geo.evaluate("window.scrollTo(0,80)")
            else:
                geo.evaluate("document.querySelector('.recommendation-panel').scrollTop=120")
            geo.evaluate("""async()=>{await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));window.geometrySamples=[];window.geometryActive=true;const sample=()=>{const b=document.querySelector('#board').getBoundingClientRect();const slot=(id,empty)=>{const e=document.querySelector(`#recommendations:not([hidden])>[data-source=${id}]`)||document.querySelector(empty);return e?.getBoundingClientRect().y||0};window.geometrySamples.push({x:b.x,y:b.y,w:b.width,h:b.height,scroll:scrollY,pane:document.querySelector('.board-panel').scrollTop,engineY:slot("engine",".studio-engine-empty"),mastersY:slot("masters",".studio-masters-empty"),turn:document.querySelector('#turn').textContent,options:document.querySelectorAll('#recommendations .move-option').length});if(window.geometryActive)requestAnimationFrame(sample)};sample()}""")
            geo.locator('#board [data-square=g8]').click()
            geo.locator('#board [data-square=f6]').click()
            geo.wait_for_function("document.querySelector('#horizon').textContent.startsWith('7 plies') && document.querySelector('#turn').textContent.startsWith('Black to move') && document.querySelectorAll('#recommendations .move-option').length===6",timeout=15000)
            geo.wait_for_timeout(350)
            samples=geo.evaluate("window.geometryActive=false;window.geometrySamples")
            assert len(samples)>10 and any(s["turn"].startswith("White to move") for s in samples) and any(s["options"]==0 for s in samples),samples
            drift={k:round(max(s[k] for s in samples)-min(s[k] for s in samples),3) for k in ("x","y","w","h","scroll","pane")+(("engineY","mastersY") if width>=1000 else ())}
            assert max(drift.values())<=1, (width,height,drift,samples[:3],samples[-3:])
            assert geo.evaluate("document.documentElement.scrollWidth<=innerWidth"), (width,height,geo.evaluate("""()=>({scrollWidth:document.documentElement.scrollWidth,innerWidth,overflow:[...document.querySelectorAll("body *")].filter(e=>e.getBoundingClientRect().right>innerWidth+1&&e.getBoundingClientRect().width>0).slice(0,15).map(e=>({tag:e.tagName,cls:String(e.className),id:e.id,right:e.getBoundingClientRect().right}))})"""))
            print("BOARD_GEOMETRY_PASS",json.dumps({"width":width,"height":height,"frames":len(samples),"drift_css_px":drift}),flush=True)
            geo.close()

        # Direct assignment from the global Studio, without leaving the board
        # or first entering the course management page.
        assign=browser.new_page(viewport={"width":1440,"height":900})
        assign.goto(url+"studio.html?draft=1&root=start&manual=1")
        assign.wait_for_function("document.querySelectorAll('#board button').length===64")
        for sq in ("e2","e4"):assign.locator('#board [data-square="'+sq+'"]').click()
        assign.locator("#course-assign").click()
        assert assign.locator("#save-dialog").is_visible()
        assert assign.locator("#save-course").input_value()=="white"
        assign.locator("#save-chapter").select_option("white-main")
        assign.locator("#save-section").select_option("white-general")
        assign.locator("#save-name").fill("Direct course assignment")
        assign.locator("#save-form button[type=submit]").click()
        assign.wait_for_url("**/studio.html?course=white&variation=**")
        saved=assign.evaluate("""()=>JSON.parse(localStorage.getItem('chesslab-repertoire-courses-v1')).courses.find(c=>c.id==='white').chapters.find(ch=>ch.id==='white-main').sections.find(s=>s.id==='white-general').variations""")
        assert len(saved)==1 and saved[0]["name"]=="Direct course assignment" and saved[0]["path"]==["e2e4"],saved
        assign.locator("#course-return").wait_for(state="visible")
        assign.close()
        print("DIRECT_STUDIO_COURSE_ASSIGNMENT_PASS",flush=True)
        # Fresh creator: actual Stockfish and deterministic, position-specific Masters,
        # independent of automatic reply play. Verify both sides and Back navigation.
        creator=browser.new_page(viewport={"width":1440,"height":900})
        creator.route("https://explorer.lichess.ovh/**",fixture)
        creator_errors=[];creator.on("pageerror",lambda e:creator_errors.append(str(e)))
        creator.goto(url+"studio.html?draft=1&root=start&manual=1")
        creator.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert creator.locator("#analysis-mode").input_value()=="hybrid"
        assert creator.locator("#auto-analyse").is_checked()
        assert not creator.locator("#auto").is_checked()
        assert creator.locator("input[id^=db-]:checked").evaluate_all("(a)=>a.map(x=>x.id)")==["db-masters"]
        def creator_ready(fen):
            creator.wait_for_function("""()=>document.querySelectorAll('#recommendations [data-source=engine] article').length===3 && document.querySelectorAll('#recommendations [data-source=masters] article').length===3 && !/loading|cross-evaluating/.test(document.querySelector('#sources').textContent)""",timeout=120000)
            assert creator.locator("#fen").text_content().split()[:4]==fen.split()[:4]
            position=chess.Board(fen)
            for u in creator.locator("#recommendations article").evaluate_all("(a)=>a.map(e=>e.dataset.uci)"):
                assert chess.Move.from_uci(u) in position.legal_moves,u
            assert not creator.locator("#auto").is_checked()
        cb=chess.Board();creator_ready(cb.fen())
        for u in ("e2e4","e7e5"):
            for sq in (u[:2],u[2:]):creator.locator('#board [data-square="'+sq+'"]').click()
            cb.push_uci(u);creator_ready(cb.fen())
        creator.locator("#back").click();cb.pop();creator_ready(cb.fen())
        creator.locator("#auto-analyse").uncheck()
        creator.locator("#analysis-mode").select_option("masters")
        creator.reload();creator.wait_for_function("document.querySelectorAll('#board button').length===64")
        assert not creator.locator("#auto-analyse").is_checked()
        assert creator.locator("#analysis-mode").input_value()=="masters"
        assert creator.locator("#recommendations article").count()==0
        assert not creator_errors,creator_errors
        creator.close()
        print("CREATOR_AUTO_ANALYSIS_BOTH_TURNS_AND_PREFERENCES_PASS",flush=True)
        # Independent python-chess PGN replay and retired-route storage preservation.
        import io
        import chess.pgn
        drill=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True)
        drill.goto(url+"?manual=1")
        drill.wait_for_function("document.querySelectorAll('#board button').length===64")
        drill.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        drill.locator(".manage-repertoire").evaluate("(e)=>e.open=true")
        pgn=b'[Event "Study"]\n\n1.e4 e5 2.Nf3 Nc6 3.Nc3 Nf6 4.Bb5 (4.d4) *'
        drill.once("dialog",lambda d:d.accept())
        drill.locator("#import-pgn").set_input_files({"name":"study.pgn","mimeType":"application/x-chess-pgn","buffer":pgn})
        drill.wait_for_function("document.querySelector('#notice').textContent.includes('Merged 8 PGN continuations')")
        with drill.expect_download() as download:
            drill.locator("#export-pgn").click()
        downloaded=download.value.path().read_text()
        pg=io.StringIO(downloaded);paths=[]
        while (game:=chess.pgn.read_game(pg)) is not None:
            assert not game.errors
            paths.append([m.uci() for m in game.mainline_moves()])
        assert len(paths)==2 and {p[-1] for p in paths}=={"f1b5","d2d4"}
        before=drill.evaluate("""()=>[localStorage.getItem('chesslab-opening-studio-v1'),localStorage.getItem('chesslab-opening-study-v1'),localStorage.getItem('chesslab-opening-drill-v1')]""")
        drill.goto(url+"drill.html");drill.wait_for_url("**/openings/")
        assert not drill.locator("#drill-start").count()
        assert drill.evaluate("""()=>[localStorage.getItem('chesslab-opening-studio-v1'),localStorage.getItem('chesslab-opening-study-v1'),localStorage.getItem('chesslab-opening-drill-v1')]""")==before
        assert drill.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print("PGN_AND_RETIRED_ROUTE_BROWSER_PASS",flush=True)
        drill.close()
        private=browser.new_page()
        private.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'masters',ids:['classic'],verify:false}))""")
        requests=[]
        private.route("https://classicchess.com/**",lambda route:(requests.append(route.request.url),route.abort()))
        private.goto(url+"?manual=1")
        private.wait_for_function("document.querySelectorAll('#board button').length===64")
        p=["e2e4","e7e5","g1f3","b8c6","b1c3"]
        b=chess.Board()
        for u in p:b.push_uci(u)
        index={"schema":1,"source":"classic","maxPly":30,"attribution":"Synthetic fixture only","games":1,"entries":[{"key":b.epd(),"path":p,"moves":[{"uci":"g8f6","white":1,"draws":0,"black":0}]}]}
        private.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        private.locator(".database-settings").evaluate("(e)=>e.open=true")
        private.locator("#database-import").set_input_files({"name":"classic.json","mimeType":"application/json","buffer":json.dumps(index).encode()})
        private.wait_for_function("document.querySelector('#database-status').textContent.includes('classic: 1 positions')")
        private.locator("#opponent-play").click()
        private.wait_for_function("document.querySelector('#turn').textContent.startsWith('White to move')")
        assert "Classic Chess union" in private.locator("#last-reply").inner_text()
        assert not requests,requests
        private.close()
        print("PRIVATE_CLASSIC_LOCAL_FALLBACK_PASS",flush=True)
        # Deep repertoire planner: independently generated legal move-11 fixture,
        # explicit bounded Masters lookup, no implicit graph write, then user saves
        # exactly one missing reply. No engine worker is allowed.
        planner=browser.new_page(viewport={"width":390,"height":844})
        planner.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'masters',ids:['masters','elite'],verify:false}));window.Worker=function(){throw Error('Planner must not start an engine')}""")
        requests=[]
        def planner_fixture(route):
            requests.append(route.request.url)
            b=chess.Board(parse_qs(urlparse(route.request.url).query)["fen"][0])
            legal_moves=sorted(m.uci() for m in b.legal_moves)[:3]
            route.fulfill(json={"white":70,"draws":10,"black":20,"moves":[{"uci":u,"white":15-i,"draws":1,"black":3} for i,u in enumerate(legal_moves)]},headers={"Access-Control-Allow-Origin":"*"})
        planner.route("https://explorer.lichess.ovh/**",planner_fixture)
        planner.goto(url+"?manual=1");planner.wait_for_function("document.querySelectorAll('#board button').length===64")
        pgn=b'[Event "Deep coverage"]\n\n1.e4 e5 2.Nf3 Nc6 3.Nc3 Nf6 4.Bb5 Bb4 5.O-O O-O 6.d3 d6 7.Bg5 Be6 8.Bxc6 bxc6 9.Ne2 h6 10.Bh4 Re8 11.Ng3 *'
        planner.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        planner.locator(".manage-repertoire").evaluate("(e)=>e.open=true")
        planner.once("dialog",lambda d:d.accept())
        planner.locator("#import-pgn").set_input_files({"name":"deep.pgn","mimeType":"application/x-chess-pgn","buffer":pgn})
        planner.wait_for_function("document.querySelector('#notice').textContent.includes('Merged 21 PGN continuations')")
        before=planner.evaluate("localStorage.getItem('chesslab-opening-studio-v1')")
        planner.locator(".advanced-tools").evaluate("(e)=>e.open=true")
        planner.locator(".coverage-planner").evaluate("(e)=>e.open=true")
        planner.locator("#coverage-scan").click()
        planner.wait_for_function("document.querySelector('#coverage-plan-status').textContent.startsWith('Scan complete')")
        assert "Opponent replies not observed" in planner.locator("#coverage-plan-results").inner_text()
        assert not requests
        planner.locator("#coverage-query").click()
        planner.wait_for_function("document.querySelector('#coverage-plan-status').textContent.includes('Masters positions queried')",timeout=30000)
        assert 1<=len(requests)<=8,requests
        assert "Missing opponent" in planner.locator("#coverage-plan-results").inner_text()
        assert planner.evaluate("localStorage.getItem('chesslab-opening-studio-v1')")==before
        planner.locator(".coverage-gap").filter(has_text="Move 11").get_by_role("button",name="Save ",exact=False).first.click()
        assert planner.evaluate("localStorage.getItem('chesslab-opening-studio-v1')")!=before
        assert planner.locator("#horizon").inner_text().startswith("22 plies")
        assert planner.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print("DEEP_COVERAGE_PLANNER_PASS",json.dumps({"fixture_requests":len(requests),"saved_reply_ply":22}),flush=True)
        planner.close()
        # Pointer drag tracks the hand, not native image-drag inertia; all chess
        # actions still go through the legal move/PGN persistence paths.
        responsive=browser.new_page(viewport={"width":1280,"height":900})
        responsive.add_init_script("""localStorage.setItem('chesslab-opening-provider-settings-v1',JSON.stringify({mode:'masters',ids:['masters'],verify:false}));window.Worker=function(){throw Error('Masters-only must not launch engine')}""")
        responsive.route("https://explorer.lichess.ovh/**",lambda route:route.fulfill(json={"white":30,"draws":20,"black":50,"moves":[]},headers={"Access-Control-Allow-Origin":"*"}))
        responsive.goto(url+"?manual=1")
        responsive.wait_for_function("document.querySelectorAll('#board button').length===64")
        def center(s):
            box=responsive.locator('#board [data-square="'+s+'"]').bounding_box()
            return box["x"]+box["width"]/2,box["y"]+box["height"]/2
        x,y=center("g8");tx,ty=center("f6")
        responsive.mouse.move(x,y);responsive.mouse.down();responsive.mouse.move(tx,ty,steps=6)
        assert responsive.locator(".cl-drag-piece").count()==1
        ghost=responsive.locator(".cl-drag-piece").bounding_box()
        assert abs(ghost["x"]+ghost["width"]/2-tx)<2 and abs(ghost["y"]+ghost["height"]/2-ty)<2
        start=time.monotonic();responsive.mouse.up()
        responsive.wait_for_function("document.querySelector('#horizon').textContent.startsWith('6 plies')")
        assert responsive.locator('#board [data-square=f6] img').count()==1
        assert responsive.locator(".cl-drag-piece").count()==0
        drag_ms=round(1000*(time.monotonic()-start),1)
        responsive.locator("#back").click()
        responsive.locator("#reply-speed").select_option("fast")
        start=time.monotonic();responsive.locator("#auto").check()
        responsive.wait_for_function("document.querySelector('#horizon').textContent.startsWith('6 plies')")
        reply_ms=round(1000*(time.monotonic()-start),1)
        assert "Fast reply — saved repertoire" in responsive.locator("#last-reply").inner_text()
        assert reply_ms<500,reply_ms
        assert responsive.evaluate("getComputedStyle(document.querySelector('#board button')).transitionDuration==='0s'")
        print("DIRECT_BOARD_INPUT_PASS",json.dumps({"drag_drop_ms":drag_ms,"fast_saved_reply_ms":reply_ms}),flush=True)
        responsive.close()
        page.unroute("https://explorer.lichess.ovh/**")
        result=page.evaluate("""async()=>{const {masters}=await import('./sources.mjs');try{const data=await masters(['e2e4','e7e5','g1f3','b8c6','b1c3','g8f6']);return {available:true,total:data.total,top:data.top.map(x=>x.uci)}}catch(e){return {available:false,error:e.message}}}""")
        print("LIVE_MASTERS_PROBE",json.dumps(result),flush=True)
        browser.close()
print("OPENING_BROWSER_PASS real local engine, mocked Masters union, custom legality, persistence and responsive layout")
