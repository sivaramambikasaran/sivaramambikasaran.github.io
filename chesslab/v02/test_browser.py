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
        page.add_init_script("sessionStorage.setItem('chesslab-full-ending','true')")
        errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
        page.goto(url+"v02/?collection=archive");assert page.locator(".sq").count()==64
        assert page.locator("#board img.piece-art").count()==3
        page.wait_for_function("Array.from(document.querySelectorAll('#board img.piece-art')).every(i=>i.complete && i.naturalWidth>0)")

        # Five-level reference-path difficulty and independently filtered challenge collections.
        assert page.evaluate("difficultyProfiles.size")==218
        assert page.locator('#difficulty option[value="expert"]').count()==1
        assert page.locator('#difficulty option[value="master"]').count()==1
        page.locator("#difficulty").select_option("master")
        assert page.evaluate("list.length>0 && list.every(a=>difficultyProfiles.get(a.id).level==='master')")
        assert "reference-line estimate" in page.locator("#difficultyEvidence").inner_text()
        page.locator("#difficulty").select_option("all")
        page.locator("#collection").select_option("only-move")
        assert page.evaluate("list.length>0 && list.every(a=>difficultyProfiles.get(a.id).critical>=3)")
        page.locator("#collection").select_option("precision")
        assert page.evaluate("list.length>0 && list.every(a=>{let d=difficultyProfiles.get(a.id);return d.critical>=5&&d.longest>=2})")
        page.locator("#collection").select_option("archive")
        assert page.evaluate("list.length")==218

        assert page.locator("#board img.piece-art").first.get_attribute("alt")==""
        assert page.locator("#due").inner_text()=="218"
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
        result=page.evaluate("""() => {let n=0; for(let i=0;i<POSITIONS.length;i++){idx=i;reset();if(displayFEN(s).split(" ")[1]!=="w")throw Error("not White to move");if(document.querySelector(".sq").getAttribute("aria-label").split(" ")[0]!=="a8")throw Error("wrong orientation");for(let j=0;j<220&&!ended;j++){let m=C.best(s,T);if(!m)throw Error("no move");move(m)}if(!ended||outcome!==(p.t?'draw':'win'))throw Error(p.id+' wrong outcome');if(p.replyPolicy===7&&JSON.stringify(history)!==JSON.stringify(p.pv.map(m=>displaySAN(m.san))))throw Error(p.id+' live/reference mismatch');n++}return n}""")
        assert result==218
        assert page.locator("#next").is_enabled()
        assert "Exercise complete!" in page.locator("#feedback").inner_text()
        assert page.locator("#due").inner_text()=="0"
        page.reload();assert page.locator("#due").inner_text()=="0"
        page.locator("#mode").select_option("due");assert "No positions" in page.locator("#objective").inner_text()
        page.locator("#mode").select_option("all");page.locator("#theme").select_option("tempo");page.locator("#startCycle").click()
        assert "0 / "+str(page.evaluate("store.cycle.ids.length")) in page.locator("#progress").inner_text()
        page.locator("#pause").click();assert page.locator("#pause").inner_text()=="Resume cycle"
        page.locator("#pause").click();assert page.locator("#pause").inner_text()=="Pause cycle"
        page.evaluate("idx=list.findIndex(a=>a.pv.length>=5);reset()")
        # Play actual variations in both colour normalisations; never substitute the stored PV.
        for defender in (0,1):
            result=page.evaluate("""defender => {
                list=POSITIONS;idx=list.findIndex(a=>a.t===defender&&a.pv.length>=5);reset();
                if(!$("reviewLine").disabled)throw Error("review enabled on empty attempt");
                let alternative=false;
                for(let i=0;i<220&&!ended;i++){
                    let best=C.best(s,T),other=C.legal(s).find(m=>m.uci!==best.uci&&(C.score(m.s,T)>1)===(p.t===0));
                    if(other&&!alternative){alternative=true;move(other)}else move(best)
                }
                if(!ended||!recorded)throw Error("played ending incomplete");
                const live=JSON.stringify({s,half,history,ended,assisted,mistake,recorded,store,seen:Array.from(seen)});
                const storage=localStorage.getItem("chesslab-v2"),last=playedFrames.length-1;
                const labels=history.slice();
                function check(i){
                    let f=playedFrames[i],expected=f.ended?[]:C.legal(f.state).map(m=>{let win=C.score(m.s,T)>1;return [displaySAN(C.san(f.state,m)),win?(p.t?"Black wins":"White wins"):"Draw",win===(C.score(f.state,T)>1)?"correct":"incorrect"]});
                    let got=Array.from($("alternatives").children,r=>[r.children[0].textContent,r.children[1].textContent,r.children[1].className]);
                    if(JSON.stringify(got)!==JSON.stringify(expected)||$("fen").textContent!==displayFEN(f.state,f.clock,i))throw Error("replay table/FEN mismatch "+i);
                    let shown=labels.slice(0,i).map((m,j)=>(j%2===0?1+Math.floor(j/2)+". ":"")+m).join(" ");
                    if($("history").textContent!==shown||!Array.from($("board").children).every(b=>b.disabled))throw Error("replay history/board mismatch");
                    for(let btn of $("board").children){let [sq,pc]=btn.getAttribute("aria-label").split(" "),a=displaySquare("abcdefgh".indexOf(sq[0])+8*(Number(sq[1])-1));let piece=a===f.state.w?"K":a===f.state.b?"k":a===f.state.p?f.state.kind:"";if(p.t&&piece)piece=piece===piece.toUpperCase()?piece.toLowerCase():piece.toUpperCase();if((pc||"")!==piece)throw Error("replay displayed wrong piece "+sq)}
                }
                $("reviewLine").click();check(0);
                for(let i=1;i<=last;i++){$("replayForward").click();check(i)}
                for(let i=last-1;i>=0;i--){$("replayBack").click();check(i)}
                $("replayLast").click();check(last);$("replayExit").click();
                if(live!==JSON.stringify({s,half,history,ended,assisted,mistake,recorded,store,seen:Array.from(seen)})||storage!==localStorage.getItem("chesslab-v2"))throw Error("review changed completed attempt");
                $("solution").click();$("step").click();let solutionFen=$("fen").textContent;
                $("reviewLine").click();$("replayLast").click();check(last);$("replayExit").click();
                if($("fen").textContent!==solutionFen)throw Error("did not restore demonstration");
                $("reset").click();if(!$("reviewLine").disabled)throw Error("stale line after reset");
                return {last,alternative};
            }""",defender)
            assert result["last"]>=3
        page.evaluate("""() => {list=POSITIONS;idx=list.findIndex(a=>a.pv.length>=5);reset();move(C.best(s,T));let before=JSON.stringify({s,history,half,store});$("reviewLine").click();$("replayLast").click();$("replayExit").click();if(!assisted||before!==JSON.stringify({s,history,half,store}))throw Error("unfinished replay must mark assistance without changing position or progress");reset()}""")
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
        # Check default educational completion on every root, without changing full-game regressions.
        checkpoint_report=page.evaluate("""() => {
          $("mode").value="all";$("theme").value="all";$("difficulty").value="all";$("collection").value="archive";
          $("fullEnding").checked=false;list=POSITIONS;let count=0,resumed=false;
          for(let i=0;i<list.length;i++){
            idx=i;reset();let expected=null;
            for(let j=0;j<220&&!ended;j++){move(C.best(s,T))}
            if(!ended||!recorded||!store.reviews[p.id].success)throw Error("educational ending incomplete "+p.id);
            if(checkpoint){
              count++;if(checkpoint.kind!=="conversion"||p.t||s.kind==="P"||C.checked(s)||!C.legal(s).length||$("next").disabled||$("continueEnding").hidden)throw Error("invalid conversion checkpoint");
              if(p.replyPolicy===7&&JSON.stringify(history)!==JSON.stringify(p.pv.slice(0,history.length).map(m=>displaySAN(m.san))))throw Error("not a reference prefix");
              if(!resumed){
                const raw=localStorage.getItem("chesslab-v2"),n=history.length;
                $("reviewLine").click();$("replayLast").click();if(!$("alternatives").children.length||!$("replayStatus").textContent.includes("training checkpoint"))throw Error("checkpoint review lost alternatives");
                $("replayExit").click();$("continueEnding").click();
                if(ended||!fullOverride||!recorded||history.length!==n)throw Error("resume changed state");
                for(let j=0;j<220&&!ended;j++)move(C.best(s,T));
                if(!ended||checkpoint||!C.checked(s)||C.legal(s).length||raw!==localStorage.getItem("chesslab-v2"))throw Error("resume did not mate or regraded");
                resumed=true
              }
            }
          }
          $("fullEnding").checked=true;idx=0;reset();return {count,resumed};
        }""")
        assert checkpoint_report["count"]>0 and checkpoint_report["resumed"]
        page.locator("#solution").click()
        page.locator("#step").click()
        page.locator("#flip").click();assert page.locator(".sq").first.get_attribute("aria-label").startswith("h1")
        page.set_viewport_size({"width":375,"height":812})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),page.evaluate("Array.from(document.querySelectorAll(\".controls, .controls label, .controls select, .layout, .panel\")).map(e=>[e.id||e.tagName,e.getBoundingClientRect().right,innerWidth])")
        assert page.evaluate("Array.from(document.querySelectorAll(\".controls select\")).every(e=>e.getBoundingClientRect().right<=innerWidth)")
        page.screenshot(path=str(ROOT/"mobile-qa.png"),full_page=True)
        page.set_viewport_size({"width":1280,"height":900});page.screenshot(path=str(ROOT/"desktop-qa.png"),full_page=True)
        # Examination is a separate, no-feedback mode; accept losing legal moves.
        exam=page.evaluate("""() => {
          // Entering examination deliberately pauses an active Woodpecker cycle.
          // Verify this one permitted transition independently, then demand byte-for-byte
          // isolation of practice storage for all examination attempts and replay.
          const prior=JSON.parse(localStorage.getItem("chesslab-v2"));
          if(!prior.cycle?.running)throw Error("fixture must have a running cycle");
          const lower=elapsed(store.cycle);
          $("mode").value="exam";$("fullEnding").checked=false;list=POSITIONS;idx=0;reset();
          const paused=JSON.parse(localStorage.getItem("chesslab-v2")),upper=elapsed(store.cycle);
          if(paused.cycle.running||paused.cycle.elapsed<lower||paused.cycle.elapsed!==upper)throw Error("exam did not pause cycle correctly");
          const expected=JSON.parse(JSON.stringify(prior));expected.cycle.running=false;expected.cycle.elapsed=paused.cycle.elapsed;
          if(JSON.stringify(expected)!==JSON.stringify(paused))throw Error("exam entry changed practice progress beyond timer pause");
          const before=localStorage.getItem("chesslab-v2");
          let summary=[];
          for(const spec of [{t:0,bad:false},{t:0,bad:true},{t:1,bad:true}]){
            idx=list.findIndex(a=>a.t===spec.t&&a.pv.length>=5&&C.legal({w:a.w,b:a.b,p:a.p,t:a.t,kind:a.kind}).some(m=>(C.score(m.s,T)>1)!==(a.t===0)));reset();
            if(!examActive||$("hint").hidden!==true||$("solution").hidden!==true||!$("reviewLine").disabled||!$("reset").disabled||!$("examReport").hidden||!$("lesson").hidden)throw Error("exam controls leak");
            $("hint").onclick();$("solution").onclick();openReplay();
            if(demo||assisted||replayAt!==-1||$("alternatives").children.length)throw Error("exam assistance leak");
            for(let i=0;i<220&&!ended;i++){
              let a=examOptions(),best=Math.max(...a.map(x=>x.v)),m=i===0&&spec.bad?a.find(x=>x.v<best):a.find(x=>x.v===best);
              // For successful play use the reference learner policy to ensure progress.
              move(i===0&&spec.bad?m.m:(C.best(s,T)||m.m));
              if(!ended&&($("feedback").textContent.includes("Correct:")||$("alternatives").children.length||!$("examReport").hidden||!$("reviewLine").disabled))throw Error("feedback leaked");
            }
            if(!ended||checkpoint||!recorded||!examReport||$("examReport").hidden)throw Error("exam did not finish formally");
            if(spec.bad&&(!examReport.first||examReport.first.ply!==1||examReport.success))throw Error("wrong exam error/result");
            if(!spec.bad&&(!examReport.success||!examReport.perfect))throw Error("good exam failed");
            const archive=localStorage.getItem(EXAM_KEY);
            $("reviewLine").click();$("replayFirst").click();if(!$("alternatives").children.length)throw Error("missing exam replay alternatives");
            $("replayExit").click();if(archive!==localStorage.getItem(EXAM_KEY))throw Error("review regraded exam");
            if(spec.bad){let b=Array.from($("examReport").querySelectorAll("button")).find(b=>b.textContent==="Review first error");if(!b)throw Error("missing first error action");b.click();if(replayAt!==0)throw Error("wrong first error position");$("replayExit").click()}
            summary.push({goal:examReport.goal,result:examReport.result,errors:examReport.errors});
          }
          if(before!==localStorage.getItem("chesslab-v2"))throw Error("exam modified practice progress");
          $("mode").value="all";idx=0;reset();if(examActive||$("hint").hidden||$("solution").hidden||!$("examReport").hidden)throw Error("practice controls not restored");
          if(before!==localStorage.getItem("chesslab-v2")||store.cycle.running)throw Error("leaving exam changed practice progress or restarted timer");
          $("pause").click();if(!store.cycle.running||store.cycle.elapsed!==paused.cycle.elapsed||JSON.stringify(store.cycle.results)!==JSON.stringify(prior.cycle.results))throw Error("cycle resume lost progress");
          $("pause").click();
          return summary
        }""")
        assert [x["result"] for x in exam]==[1,0,-1],exam
        assert not errors,errors
        browser.close()
print("PASS: direct course URL, first-move completion guard, 218 full games, local persistence, due review, fixed-set timer, demonstration, flip, responsive layout and no page errors.")
