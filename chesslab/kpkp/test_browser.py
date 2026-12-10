"""Browser smoke tests, including all 200 offline reference lines."""
import functools, http.server, threading, json, os, sys
from urllib.parse import urlparse, parse_qs
import chess, chess.syzygy
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/"manifest.json").read_text())
strong_cache=manifest.get("replyPolicy",0)>=manifest.get("runtimeReplyPolicy",2)
# Legacy-corpus tests use the actual locally downloaded Syzygy data as a mock HTTP service.
tb=chess.syzygy.open_tablebase(sys.argv[1]) if len(sys.argv)>1 else None
Handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT.parent))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/kpkp/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":1280,"height":900})
        page.add_init_script("sessionStorage.setItem('chesslab-full-ending','true')")
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        unexpected=[]
        exam_probe=False
        def tablebase(route):
            if not exam_probe:unexpected.append(route.request.url)
            if (strong_cache and not exam_probe) or tb is None:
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
        page.goto(url);page.wait_for_function("positions.length===%d && !!choices && !busy"%manifest["count"])
        assert page.locator(".sq").count()==64
        assert page.locator("#board img.piece-art").count()==4
        page.wait_for_function("Array.from(document.querySelectorAll('#board img')).every(i=>i.complete && i.naturalWidth>0)")

        # Five-level reference-path difficulty and independently filtered challenge collections.
        assert page.evaluate("difficultyProfiles.size")==manifest["count"]
        assert page.locator('#difficulty option[value="expert"]').count()==1
        assert page.locator('#difficulty option[value="master"]').count()==1
        page.locator("#difficulty").select_option("master")
        page.wait_for_function("!!choices && !busy")
        assert page.evaluate("list.length>0 && list.every(a=>difficultyProfiles.get(a.id).level==='master')")
        assert "reference-line estimate" in page.locator("#difficultyEvidence").inner_text()
        page.locator("#difficulty").select_option("all")
        page.wait_for_function("!!choices && !busy")
        page.locator("#collection").select_option("only-move")
        page.wait_for_function("!!choices && !busy")
        assert page.evaluate("list.length>0 && list.every(a=>difficultyProfiles.get(a.id).critical>=3)")
        page.locator("#collection").select_option("precision")
        page.wait_for_function("!!choices && !busy")
        assert page.evaluate("list.length>0 && list.every(a=>{let d=difficultyProfiles.get(a.id);return d.critical>=5&&d.longest>=2})")
        page.locator("#collection").select_option("all")
        page.wait_for_function("!!choices && !busy")
        assert page.evaluate("list.length")==manifest["count"]

        assert page.locator("#next").is_disabled()
        page.evaluate("""() => {let m=choices[0].m;click(m.f);click(m.to);if(pending.length)choosePromotion(m.promo)}""")
        page.wait_for_function("!busy && !!choices")
        assert page.locator("#next").is_disabled()
        assert page.locator("#history").inner_text().startswith("1.")
        assert page.locator("#fen").inner_text().split()[1]=="w"
        # Exercise the real modal using a verified White promotion state from the corpus.
        info=page.evaluate("""() => {for(let a of positions){for(let [f,best,moves] of a.states){let st=R.parse(f);if(st.t!=='w')continue;let m=R.legal(st).find(m=>m.promo==='q'&&moves.some(x=>x[0]===m.uci&&x[2]===a.objective));if(!m)continue;idx=list.findIndex(x=>x.id===a.id);reset(false,false);s=st;states=[s];choices=moves.map(x=>({uci:x[0],san:x[1],v:x[2],m:R.legal(s).find(y=>y.uci===x[0])}));render();return {from:R.sq(m.f),to:R.sq(m.to),uci:m.uci,fen:R.fen(s)}}}throw Error('no verified queen promotion')}""")
        page.set_viewport_size({"width":375,"height":812})
        def open_promotion():
            page.locator("#board button[aria-label^='"+info["from"]+"']").click()
            page.locator("#board button[aria-label^='"+info["to"]+"']").click()
            page.locator("#promotion").wait_for(state="visible")
            assert page.locator("#promotion [data-promo]:enabled").count()==4
            assert page.evaluate("document.activeElement.dataset.promo")=="q"
            assert page.evaluate("(()=>{let r=document.querySelector('#promotion').getBoundingClientRect();return r.top>=0&&r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()")
            assert page.locator("#fen").inner_text()==info["fen"]
        open_promotion()
        page.keyboard.press("Escape")
        assert not page.locator("#promotion").is_visible()
        assert page.locator("#fen").inner_text()==info["fen"]
        # The source remains selected after cancellation; click destination directly.
        page.locator("#board button[aria-label^='"+info["to"]+"']").click()
        page.locator("#promotion").wait_for(state="visible")
        # Intercept only the subsequent lookup so this isolated UI test does not depend on remote branches.
        page.evaluate("window.promotionOriginalPrepare=prepare;prepare=()=>{}")
        page.get_by_role("button",name="Promote to queen",exact=True).click()
        assert not page.locator("#promotion").is_visible()
        assert "=Q" in page.locator("#history").inner_text()
        assert page.evaluate("s.b[R.ix('"+info["to"]+"')]==='Q'")
        page.evaluate("prepare=window.promotionOriginalPrepare;idx=0;reset(false,false)")
        page.set_viewport_size({"width":1280,"height":900})
        page.evaluate("prepare(epoch)")
        page.wait_for_function("!busy && !!choices")
        if manifest.get("runtimeReplyPolicy",manifest.get("replyPolicy",0))>=3:
            # The exact screenshot regression must be reached through the actual computer reply path.
            fixture=page.evaluate("""async () => {idx=list.findIndex(x=>x.id==='KPKP-e1049d10402a');reset(false,false);await prepare(epoch);for(let u of ['e6e7','e7e8q']){let m=choices.find(a=>a.uci===u)?.m;if(!m)throw Error('fixture move unavailable');submit(m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error('fixture lookup failed')}return {history,fen:R.fen(s)}}""")
            assert fixture["history"]==["e7","b3","e8=Q","b2"],fixture
            assert fixture["fen"]=="3KQ3/8/8/8/8/k7/1p6/8 w - - 0 3"
            if manifest.get("runtimeReplyPolicy",0)>=4:
                response=page.evaluate("""async () => {let m=choices.find(a=>a.uci==='e8e1')?.m;if(!m)throw Error('Qe1 unavailable');submit(m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error('Qe1 lookup failed');return {history,retained:s.b.some(x=>x==='p'),fen:R.fen(s)}}""")
                assert response["history"][4]=="Qe1" and response["retained"],response
                assert not response["history"][5].startswith("b1="),response
                # The actual Qe1 branch is different from the stored reference.
                replay=page.evaluate("""async () => {
                    let before=JSON.stringify({s,states,history,choices,ended,recorded,store}),raw=localStorage.getItem(KEY);
                    let last=playedFrames.length-1,labels=history.slice(),frames=playedFrames.slice();
                    if(last!==history.length||frames.some(f=>!f.ended&&!f.options?.length))throw Error("missing actual tablebase frame");
                    let expected=[];
                    for(let i=0;i<=last;i++){
                        let f=frames[i],opts=f.ended?[]:await analyze(f.state,epoch,frames.slice(0,i+1).map(x=>x.state));
                        let best=Math.max(...opts.map(a=>a.v));
                        expected.push(opts.map(a=>{let v=f.state.t==="w"?a.v:-a.v;return [a.san,v===1?"White wins":v===0?"Draw":"Black wins",a.v===best?"correct":"incorrect"]}).sort((a,b)=>a[0].localeCompare(b[0])));
                    }
                    function check(i){
                        let got=Array.from($("alternatives").children,r=>[r.children[0].textContent,r.children[1].textContent,r.children[1].className]).sort((a,b)=>a[0].localeCompare(b[0]));
                        if(JSON.stringify(got)!==JSON.stringify(expected[i])||$("fen").textContent!==R.fen(frames[i].state))throw Error("wrong replay table/FEN "+i);
                        let shown=labels.slice(0,i).map((m,j)=>(j%2===0?1+Math.floor(j/2)+". ":"")+m).join(" ");
                        if($("history").textContent!==shown||!Array.from($("board").children).every(b=>b.disabled))throw Error("wrong replay history or interactive board");
                        for(let btn of $("board").children){let [sq,pc]=btn.getAttribute("aria-label").split(" ");if((pc||".")!==frames[i].state.b[R.ix(sq)])throw Error("wrong replay piece "+sq)}
                    }
                    $("reviewLine").click();check(0);
                    for(let i=1;i<=last;i++){$("replayForward").click();check(i)}
                    for(let i=last-1;i>=0;i--){$("replayBack").click();check(i)}
                    $("replayLast").click();check(last);$("replayExit").click();
                    if(!assisted||before!==JSON.stringify({s,states,history,choices,ended,recorded,store})||raw!==localStorage.getItem(KEY))throw Error("review mutated live attempt or progress");
                    $("demo").click();$("step").click();let solutionFen=$("fen").textContent;
                    $("reviewLine").click();$("replayLast").click();check(last);$("replayExit").click();
                    if($("fen").textContent!==solutionFen)throw Error("did not restore demonstration");
                    return last;
                }""")
                assert replay==6,replay

            if manifest.get("runtimeReplyPolicy",0)>=6:
                defence=page.evaluate("""async () => {
                    idx=list.findIndex(x=>x.id==='KPKP-e1049d10402a');reset(false,false);
                    for(let u of 'e6e7 b4b3 e7e8q b3b2 e8e1 a3a2 e1a5 a2b1 d8d7 b1c2 a5a2 c2c1 a2c4 c1d2 c4b3'.split(' ')){
                        let m=R.legal(s).find(x=>x.uci===u);if(!m||play(m))throw Error('invalid supplied history '+u)}
                    let before=R.fen(s);await prepare(epoch);
                    if(retryAction)throw Error('defended pawn lookup failed');
                    return {before,history,fen:R.fen(s),retained:s.b[R.ix('b2')]==='p'};
                }""")
                assert defence["before"]=="8/3K4/8/8/8/1Q6/1p1k4/8 b - - 11 8",defence
                assert defence["history"][-1]=="Kc1" and defence["retained"],defence
            page.evaluate("idx=0;reset(false,false)");page.evaluate("prepare(epoch)")
            page.wait_for_function("!busy && !!choices")
        # Run all games through the actual training interface; strong-cache runs must not require the network.
        result=page.evaluate("""async () => {let n=0;for(let i=0;i<positions.length;i++){idx=i;reset(false,false);await prepare(epoch);for(let j=0;j<500&&!ended;j++){let m=choices?.[0]?.m;if(!m)throw Error(p.id+' no cached choice');submit(m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error(p.id+' unexpected remote branch')}if(!ended||!recorded||!store.reviews[p.id].success)throw Error(p.id+' incomplete '+JSON.stringify({fen:R.fen(s),history,ended,recorded,assisted,mistake,feedback:$("feedback").textContent,review:store.reviews[p.id]}));if(replyPolicy>=7&&(states.length!==p.states.length+1||p.states.some((r,j)=>R.fen(states[j])!==r[0])))throw Error(p.id+' live/reference mismatch');n++}return n}""")
        assert result==manifest["count"]
        # Review a completed real game, including the terminal frame, without regrading.
        completed=page.evaluate("""() => {
            const before=JSON.stringify({s,states,history,ended,assisted,mistake,recorded,store}),raw=localStorage.getItem(KEY),last=playedFrames.length-1;
            if(!ended||!recorded||last!==history.length)throw Error("missing completed line");
            $("reviewLine").click();$("replayLast").click();
            if($("alternatives").children.length||$("fen").textContent!==R.fen(s))throw Error("terminal replay shows stale alternatives");
            $("replayFirst").click();
            if(!$("alternatives").children.length||$("fen").textContent!==p.fen)throw Error("missing initial replay table");
            $("replayExit").click();
            if(before!==JSON.stringify({s,states,history,ended,assisted,mistake,recorded,store})||raw!==localStorage.getItem(KEY))throw Error("completed review regraded attempt");
            return last;
        }""")
        assert completed>0

        if strong_cache:assert not unexpected,unexpected[:5]
        page.locator("#theme").select_option("critical");page.wait_for_function("!!choices && !busy")
        assert page.evaluate("list.length")==manifest["criticalRaceCount"]
        page.locator("#theme").select_option("all");page.wait_for_function("!!choices && !busy")
        assert page.locator("#due").inner_text()=="0"
        page.reload();page.wait_for_function("positions.length===%d && !!choices && !busy"%manifest["count"])
        assert page.locator("#due").inner_text()=="0"
        page.locator("#theme").select_option("tempo");page.wait_for_function("!!choices && !busy")
        page.locator("#cycle").click();page.wait_for_function("!!choices && !busy")
        assert "0 / "+str(page.evaluate("store.cycle.ids.length")) in page.locator("#progress").inner_text()
        page.locator("#pause").click();assert page.locator("#pause").inner_text()=="Resume cycle"
        page.locator("#demo").click();page.locator("#step").click();assert page.locator("#history").inner_text().startswith("1.")
        # Every demonstration position must render its own verified move list,
        # with absolute White/Black outcomes and side-to-move highlighting.
        for objective in (0,1):
            page.evaluate("(objective) => {list=positions;idx=list.findIndex(a=>a.objective===objective&&a.pv.length>=5);reset(false,false)}",objective)
            page.locator("#demo").click()
            result=page.evaluate("""() => {
                let sides=new Set(),plies=0;
                function check(){let actual=Array.from($("alternatives").children,r=>[r.children[0].textContent,r.children[1].textContent,r.children[1].className]);
                    let expected=[];if(!ended){let row=p.states[history.length];if(row[0]!==R.fen(s))throw Error("wrong reference position");let best=Math.max(...row[2].map(a=>a[2]));
                    expected=row[2].map(a=>{let v=s.t==="w"?a[2]:-a[2];return [a[1],v===1?"White wins":v===0?"Draw":"Black wins",a[2]===best?"correct":"incorrect"]});sides.add(s.t)}
                    if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error(p.id+" stale solution table at "+R.fen(s));}
                check();while(!ended&&plies<p.pv.length){$("step").click();plies++;check()}
                if(!ended||sides.size!==2||!$("step").hidden)throw Error("demo did not terminate");return plies;
            }""")
            assert result>=5
            page.locator("#reset").click()
            assert page.locator("#alternatives > div").count()==0
            page.wait_for_function("!!choices && !busy")
        # All 240 roots also complete in educational mode, at a valid
        # checkpoint or a formal terminal position. Test the user's race exactly.
        checkpoint_report=page.evaluate("""async () => {
          $("mode").value="all";$("theme").value="all";$("difficulty").value="all";$("collection").value="all";
          $("fullEnding").checked=false;list=positions;let count=0,race=null;
          for(let i=0;i<list.length;i++){
            idx=i;reset(false,false);await prepare(epoch);
            for(let j=0;j<500&&!ended;j++){let m=choices?.[0]?.m;if(!m)throw Error(p.id+" no choice");submit(m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error(p.id+" unexpected lookup")}
            if(!ended||!recorded||!store.reviews[p.id].success)throw Error("educational ending incomplete "+p.id);
            if(checkpoint){
              count++;if(R.terminal(s,states)||R.checked(s)||s.b.some(x=>x==="P"||x==="p")||$("next").disabled||$("continueEnding").hidden)throw Error("invalid checkpoint");
              if(replyPolicy>=7&&p.states.slice(0,history.length+1).some((r,j)=>R.fen(states[j])!==r[0]))throw Error("not reference prefix");
            }
            if(p.id==="KPKP-4bc420130d75"){
              if(!checkpoint||checkpoint.good!==14||checkpoint.total!==23||history.length!==4)throw Error("user race checkpoint mismatch");
              const raw=localStorage.getItem(KEY),before=R.fen(s);race=history.slice();
              $("reviewLine").click();$("replayLast").click();
              if($("alternatives").children.length!==23||!$("replayStatus").textContent.includes("training checkpoint"))throw Error("checkpoint review missing alternatives");
              $("replayExit").click();$("continueEnding").click();while(busy)await new Promise(r=>setTimeout(r,0));
              if(ended||!fullOverride||!recorded||R.fen(s)!==before)throw Error("resume changed position");
              for(let j=0;j<500&&!ended;j++){submit(choices[0].m);while(busy)await new Promise(r=>setTimeout(r,0));if(retryAction)throw Error("resume lookup failed")}
              if(!ended||checkpoint||R.terminal(s,states)?.v!==0||raw!==localStorage.getItem(KEY))throw Error("resume did not draw or regraded");
              $("demo").click();for(let j=0;j<4;j++)$("step").click();
              if(!checkpoint||history.length!==4||$("alternatives").children.length!==23)throw Error("demonstration checkpoint mismatch");
              $("continueEnding").click();if(ended||!fullOverride||$("step").hidden)throw Error("demonstration did not resume");
              while(!ended&&stepIndex<p.pv.length)$("step").click();
              if(!ended||checkpoint||R.terminal(s,states)?.v!==0||raw!==localStorage.getItem(KEY))throw Error("demonstration terminal mismatch")
            }
          }
          $("fullEnding").checked=true;idx=0;reset(false,false);await prepare(epoch);return {count,race};
        }""")
        assert checkpoint_report["count"]>0 and checkpoint_report["race"]==["a7","g2","a8=Q","g1=Q"]
        if strong_cache:assert not unexpected,unexpected[:5]
        page.set_viewport_size({"width":375,"height":812});assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),page.evaluate("Array.from(document.querySelectorAll(\".controls, .controls label, .controls select, .layout, .panel\")).map(e=>[e.id||e.tagName,e.getBoundingClientRect().right,innerWidth])")
        assert page.evaluate("Array.from(document.querySelectorAll(\".controls select\")).every(e=>e.getBoundingClientRect().right<=innerWidth)")
        page.screenshot(path=str(ROOT/"mobile-qa.png"),full_page=True)
        page.set_viewport_size({"width":1280,"height":900});page.screenshot(path=str(ROOT/"desktop-qa.png"),full_page=True)
        # Novel examination branches are evaluated by the independent local
        # Syzygy mock, never by real network calls. Existing reference tests above
        # continue to block every external lookup.
        if tb:
            exam_probe=True
            exam=page.evaluate("""async () => {
              const before=localStorage.getItem(KEY);$("mode").value="exam";$("fullEnding").checked=false;list=positions;
              const specs=[["KPKP-e34567a3d89d",null,1],["KPKP-e34567a3d89d","g3f2",0],["KPKP-24dcd284b0c0","h3g3",-1],["KPKP-4bc420130d75",null,0]];
              let summary=[];
              for(let [id,bad,expected] of specs){
                idx=list.findIndex(a=>a.id===id);reset(false,false);await prepare(epoch);
                if(!examActive||!$("hint").hidden||!$("demo").hidden||!$("reviewLine").disabled||!$("reset").disabled||!$("examReport").hidden||!$("lesson").hidden)throw Error("exam controls leak");
                $("hint").onclick();$("demo").onclick();openReplay();
                if(demo||assisted||replayAt!==-1||$("alternatives").children.length)throw Error("exam assistance leak");
                for(let i=0;i<500&&!ended;i++){
                  let a=i===0&&bad?choices.find(x=>x.uci===bad):choices[0];
                  if(!a)throw Error("missing verified exam choice");
                  submit(a.m);while(busy)await new Promise(r=>setTimeout(r,0));
                  if(retryAction)throw Error("exam lookup failed");
                  if(!ended&&($("alternatives").children.length||!$("examReport").hidden||!$("reviewLine").disabled))throw Error("feedback leaked");
                }
                if(!ended||checkpoint||!recorded||!examReport||$("examReport").hidden||R.terminal(s,states)?.v!==expected)throw Error("exam terminal mismatch "+id+" "+JSON.stringify(examReport));
                if(bad&&(!examReport.first||examReport.first.ply!==1||examReport.success))throw Error("wrong error report");
                if(!bad&&(!examReport.success||!examReport.perfect))throw Error("good exam failed");
                if(id==="KPKP-4bc420130d75"&&history.length!==p.pv.length)throw Error("exam stopped at educational checkpoint");
                let raw=localStorage.getItem(EXAM_KEY);$("reviewLine").click();$("replayFirst").click();
                if(!$("alternatives").children.length)throw Error("missing exam replay alternatives");
                $("replayExit").click();if(raw!==localStorage.getItem(EXAM_KEY))throw Error("exam review regraded");
                summary.push({goal:examReport.goal,result:examReport.result,errors:examReport.errors});
              }
              if(before!==localStorage.getItem(KEY))throw Error("exam modified practice progress");
              $("mode").value="all";idx=0;reset(false,false);await prepare(epoch);
              if(examActive||$("hint").hidden||$("demo").hidden||!$("examReport").hidden)throw Error("practice controls not restored");
              return summary
            }""")
            assert [x["result"] for x in exam]==[1,0,-1,0],exam
            exam_probe=False
        assert not errors,errors
        browser.close()
if tb:tb.close()
print("PASS: all full games, first-move guard, artwork, White orientation, storage, cycles and responsive layout; strong cache:",strong_cache)
