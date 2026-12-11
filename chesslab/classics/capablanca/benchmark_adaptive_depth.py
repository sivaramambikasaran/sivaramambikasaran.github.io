"""Default-depth cold/warm browser action latency, and held-out depth-risk research.
No adaptive early stopping is enabled in production. Every comparison uses same-depth
root and restricted searches and preserves the published 50cp/mate grading semantics."""
import functools,http.server,threading,json,statistics,os
from pathlib import Path
import chess
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1]
records=json.loads((D/"chapter3.json").read_text())["records"]
base=json.loads((D/"chapter3-training-pack.json").read_text());keys={tuple(x[:3]) for x in base["facts"]}
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
def summary(a):
 s=sorted(a);return {"n":len(s),"median":round(statistics.median(s),1),"p95":round(s[int(.95*(len(s)-1))],1),"max":round(max(s),1),"under100":sum(x<100 for x in s)}
def choose(b):
 # Deterministic selection across capture/check/quiet types, not random and not
 # weighted by actual learner frequencies. Include uncached tactical moves.
 legal=list(b.legal_moves);legal.sort(key=lambda m:m.uci())
 groups=[[m for m in legal if b.gives_check(m)],[m for m in legal if b.is_capture(m)],[m for m in legal if not b.gives_check(m) and not b.is_capture(m)]]
 chosen=[]
 for g in groups:
  uncached=[m for m in g if (b.fen(),14,m.uci()) not in keys and m.uci() not in chosen]
  if uncached:chosen.append(uncached[len(uncached)//2].uci())
 return chosen
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/classics/capablanca/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();ui=[];risk=[];pre=[]
  for r in records:
   root=chess.Board(r["fen"]);choices=choose(root)
   assert choices
   # Real UI, original cache disabled to separate cold startup from warm search.
   p=browser.new_page(viewport={"width":390,"height":844})
   p.route("**/chapter3-training-pack.json",lambda route:route.abort())
   p.route("**/chapter3-expanded-pack.json",lambda route:route.abort())
   p.goto(url+"middlegame-pilot.html?example="+r["id"]);p.wait_for_function("document.querySelectorAll('#board button').length===64")
   assert p.locator("#depth").input_value()=="14"
   p.locator("#limit").select_option("2");p.locator("#start").click()
   for i in range(2):
    if p.locator("#turn").inner_text()=="Session finished":break
    b=chess.Board(p.locator("#board").get_attribute("data-fen"))
    u=choices[-1] if i==0 else choose(b)[-1] if choose(b) else next(iter(b.legal_moves)).uci()
    p.locator(f'#board [data-square="{u[:2]}"]').click();p.locator(f'#board [data-square="{u[2:4]}"]').click()
    p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'",timeout=120000)
    assert "Decision not recorded" not in p.locator("#status").inner_text()
    assert p.locator("#board").get_attribute("data-last-cached")=="false"
    ui.append({"id":r["id"],"fen":b.fen(),"uci":u,"phase":"cold" if i==0 else "warm","ms":float(p.locator("#board").get_attribute("data-last-action-ms"))})
   p.close()
   # Root and next-position samples outside the original cache. A new page
   # prevents the module-global search cache from contaminating timing trials.
   cases=[{"fen":root.fen(),"uci":u} for u in choices]
   cases += [{"fen":x["fen"],"uci":x["uci"]} for x in ui if x["id"]==r["id"] and x["phase"]=="warm"]
   for case in cases:
    p=browser.new_page();p.goto(url+"middlegame-pilot.html")
    data=p.evaluate("""async ({fen,uci})=>{
     const {PositionEngine,assess}=await import('./engine-assessment.mjs');
     const {Chess}=await import('../../openings/vendor/chess.mjs');
     const e=new PositionEngine(),g=new Chess(fen),m=g.move({from:uci.slice(0,2),to:uci.slice(2,4),promotion:uci[4]}),rows=[];
     for(const depth of [10,12,14,18]){
      const t=performance.now(),grade=await e.grade(fen,uci,{depth});let reply=null;
      if(!g.isGameOver())reply=await e.search(g.fen(),{depth});
      rows.push({depth,grade,reply,ms:performance.now()-t})
     }
     // Audit shallow proposed reply against the same deep defender baseline.
     const deep=rows.at(-1).reply;let shallowReplySafe=null;
     if(deep&&rows[1].reply){const u=rows[1].reply.uci;const other=u===deep.uci?deep:await e.search(g.fen(),{depth:18,restrict:u});shallowReplySafe=deep.kind===other.kind&&(deep.kind==='cp'?other.value>=deep.value-25:Math.sign(deep.value)===Math.sign(other.value)&&Math.abs(deep.value-other.value)<=2)}
     e.dispose();return {rows,quiet:!m.captured&&!m.promotion&&!/[+#]/.test(m.san)&&!new Chess(fen).isCheck(),shallowReplySafe}
    }""",case);p.close()
    a,b,c,d=data["rows"]
    # Conservative early-stop candidate: quiet, same best move and reply,
    # bounded stable centipawn scores and a margin from the grading threshold.
    ga,gb=a["grade"],b["grade"]
    allcp=all(x["kind"]=="cp" and abs(x["value"])<=400 for x in [ga["best"],ga["played"],gb["best"],gb["played"]])
    stable=allcp and data["quiet"] and ga["best"]["uci"]==gb["best"]["uci"] and ga["accepted"]==gb["accepted"] and abs(ga["best"]["value"]-gb["best"]["value"])<=25 and abs(ga["played"]["value"]-gb["played"]["value"])<=25 and (gb["loss"]<=15 or gb["loss"]>=100) and a["reply"] and b["reply"] and a["reply"]["kind"]==b["reply"]["kind"]=="cp" and a["reply"]["uci"]==b["reply"]["uci"] and abs(a["reply"]["value"]-b["reply"]["value"])<=25
    risk.append({"id":r["id"],**case,**data,"earlyCandidate":bool(stable),"gradeMismatch12vs14":gb["accepted"]!=c["grade"]["accepted"],"gradeMismatch12vs18":gb["accepted"]!=d["grade"]["accepted"]})
   # Same-depth prefetch experiment, no depth reduction. Fresh page each arm.
   case={"fen":root.fen(),"uci":choices[-1]}
   arms=[]
   for warm in (False,True):
    p=browser.new_page();p.goto(url+"middlegame-pilot.html")
    result=p.evaluate("""async ({fen,uci,warm})=>{
     const {TrainingEngine}=await import('./middlegame-cache.mjs');
     const {MiddlegameSession}=await import('./middlegame-session.mjs');
     const e=new TrainingEngine();const t=performance.now();if(warm)await e.search(fen,{depth:14});const prep=performance.now()-t;
     const s=new MiddlegameSession({fen,engine:e,depth:14,decisions:1});const t2=performance.now(),result=await s.submit(uci),ms=performance.now()-t2;
     e.dispose();return {prep,ms,record:result.records[0],after:result.fen}
    }""",{**case,"warm":warm});p.close();arms.append(result)
   pre.append({"id":r["id"],"cold":arms[0],"prefetched":arms[1],"sameResult":arms[0]["record"]["grade"]==arms[1]["record"]["grade"] and arms[0]["after"]==arms[1]["after"]})
  browser.close()
for x in risk:
 for row in x["rows"]:
  for a in (row["grade"]["best"],row["grade"]["played"]):
   b=chess.Board(x["fen"]);assert a["depth"]==row["depth"] and a["uci"]==a["pv"][0]
   for u in a["pv"]:b.push_uci(u)
  if row["reply"]:
   b=chess.Board(x["fen"]);b.push_uci(x["uci"])
   for u in row["reply"]["pv"]:b.push_uci(u)
print("DEFAULT14_COLD",json.dumps(summary([x["ms"] for x in ui if x["phase"]=="cold"])),flush=True)
print("DEFAULT14_WARM",json.dumps(summary([x["ms"] for x in ui if x["phase"]=="warm"])),flush=True)
early=[x for x in risk if x["earlyCandidate"]]
print("ADAPTIVE_RISK",json.dumps({"cases":len(risk),"12vs14GradeDisagreements":sum(x["gradeMismatch12vs14"] for x in risk),"12vs18GradeDisagreements":sum(x["gradeMismatch12vs18"] for x in risk),"unsafe12ReplyAt18":sum(x["shallowReplySafe"] is False for x in risk),"earlyCandidates":len(early),"earlyDisagreements14":sum(x["gradeMismatch12vs14"] for x in early),"earlyDisagreements18":sum(x["gradeMismatch12vs18"] for x in early),"earlyUnsafeReplies":sum(x["shallowReplySafe"] is False for x in early)}),flush=True)
print("PREFETCH14",json.dumps({"cold":summary([x["cold"]["ms"] for x in pre]),"prefetched":summary([x["prefetched"]["ms"] for x in pre]),"preparation":summary([x["prefetched"]["prep"] for x in pre]),"identical":sum(x["sameResult"] for x in pre)}),flush=True)
(Path(os.environ.get("RUNNER_TEMP","."))/"chapter3-depth-research.json").write_text(json.dumps({"ui":ui,"risk":risk,"prefetch":pre},separators=(",",":"))+"\n")
print("DEPTH_RESEARCH_PASS",flush=True)
