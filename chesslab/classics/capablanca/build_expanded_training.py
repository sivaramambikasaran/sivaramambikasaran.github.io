"""Expand all legal root moves at depth 14, plus all legal second moves at selected
alternative positions. Preserve the published cache byte-for-byte. Research artifact only."""
import functools,http.server,threading,json,os,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path(__file__).parent;ROOT=D.parents[1]
records=json.loads((D/"chapter3.json").read_text())["records"]
base=json.loads((D/"chapter3-training-pack.json").read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start();url=f"http://127.0.0.1:{server.server_port}/"
 with sync_playwright() as pw:
  browser=pw.chromium.launch();page=browser.new_page();page.goto(url+"classics/capablanca/middlegame-pilot.html")
  out=page.evaluate("""async ({records,base})=>{
   const {TrainingEngine}=await import('./middlegame-cache.mjs');
   const {PositionEngine,uci}=await import('./engine-assessment.mjs');
   const {Chess}=await import('../../openings/vendor/chess.mjs');
   const engine=new TrainingEngine({pack:base,record:true}),depth=14,opts={depth};
   const oldFacts=new Set(base.facts.map(x=>JSON.stringify(x.slice(0,3)))),oldPolicies=new Set(base.policies.map(x=>JSON.stringify(x.slice(0,2))));
   const roots=[],branches=[],newPolicyRoots=new Set(),visited=new Map();
   const push=(g,u)=>g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]});
   const rank=a=>a.kind==='cp'?a.value:a.value>0?100000-Math.abs(a.value):-100000+Math.abs(a.value);
   async function enumerate(fen){
    if(visited.has(fen))return visited.get(fen);
    const g=new Chess(fen),best=await engine.search(fen,opts),rows=[];
    for(const u of g.moves({verbose:true}).map(uci).sort()){
     const grade=await engine.grade(fen,u,opts),b=new Chess(fen);push(b,u);const afterLearner=b.fen();
     let reply=null,endpoint=null;
     if(!b.isGameOver()){reply=(await engine.search(b.fen(),opts)).uci;push(b,reply);if(!b.isGameOver())endpoint=await engine.search(b.fen(),opts)}
     rows.push({uci:u,accepted:grade.accepted,rank:rank(grade.played),afterLearner,reply,after:b.fen(),endpoint:!!endpoint});
    }
    const result={fen,best:best.uci,rows};visited.set(fen,result);return result;
   }
   async function practical(row){
    if(!row.reply)return null;
    const policy=await engine.practical(row.afterLearner,{depth:10,fallbackDepth:14}),g=new Chess(row.afterLearner);push(g,policy.selected.uci);
    if(!g.isGameOver())await engine.search(g.fen(),opts);
    if(!oldPolicies.has(JSON.stringify([row.afterLearner,10])))newPolicyRoots.add(row.afterLearner);
    return {reply:policy.selected.uci,after:g.fen()};
   }
   for(const r of records){
    const root=await enumerate(r.fen),g=new Chess(r.fen),hist=uci(g.move(r.line[0]));
    const ranked=root.rows.filter(x=>x.uci!==root.best&&x.reply).sort((a,b)=>b.rank-a.rank||a.uci.localeCompare(b.uci));
    const selected=[...new Set([...ranked.slice(0,2).map(x=>x.uci),hist])].filter(u=>root.rows.some(x=>x.uci===u&&x.reply));
    roots.push({id:r.id,...root,selected,historical:hist});
    for(const u of selected){
     const row=root.rows.find(x=>x.uci===u),pr=await practical(row);
     for(const [mode,after] of [['strongest',row.after],['practical',pr?.after]]){
      if(!after||new Chess(after).isGameOver())continue;
      const branch=await enumerate(after);
      // Deep practical policies for the best two second decisions, no policy
      // generation on other moves; their strongest fallback remains cached.
      const top=branch.rows.filter(x=>x.reply).sort((a,b)=>b.rank-a.rank||a.uci.localeCompare(b.uci)).slice(0,2);
      const policies=[];for(const x of top)policies.push({uci:x.uci,...await practical(x)});
      branches.push({id:r.id,first:u,mode,...branch,practical:policies});
     }
    }
   }
   const full=engine.export({full:true}),hot=engine.export();
   const facts=hot.facts.filter(x=>!oldFacts.has(JSON.stringify(x.slice(0,3))));
   const policies=full.policies.filter(x=>!oldPolicies.has(JSON.stringify(x.slice(0,2))));
   const auditFacts=full.facts.filter(x=>!oldFacts.has(JSON.stringify(x.slice(0,3))));
   engine.dispose();return {pack:{schema:base.schema,facts,policies},audit:{facts:auditFacts,policies},coverage:{depth,roots,branches}};
  }""",{"records":records,"base":base});browser.close()
target=Path(os.environ.get("RUNNER_TEMP","."));target.mkdir(exist_ok=True)
for name,value in out.items():
 p=target/("chapter3-expanded-"+name+".json");p.write_text(json.dumps(value,separators=(",",":"))+"\n")
 print("ARTIFACT",name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
print("EXPANSION",len(out["pack"]["facts"]),len(out["pack"]["policies"]),"audit facts",len(out["audit"]["facts"]),"root moves",sum(len(x["rows"]) for x in out["coverage"]["roots"]),"second positions",len({x["fen"] for x in out["coverage"]["branches"]}),flush=True)
