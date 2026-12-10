"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const R=require("./rules.js").Rules,C=require("./challenge.js").Challenge,P=require("./precision.js").Precision,A=require("./adjudication.js").Adjudication;
const read=f=>JSON.parse(fs.readFileSync(path.join(__dirname,f),"utf8"));
const manifest=read("manifest.json");
async function synthetic(){
 assert.equal(P.demand(1,1),0);assert.equal(P.demand(5,1),180);assert.equal(P.demand(4,2),50);
 // A tempting continuation has a correct escape with no pressure. The
 // minimax must prefer B: both of its correct continuations require precision.
 const graph={root:["A","B"],A:["a1","a2","badA"],B:["b1","b2","badB"],a1:["x"],a2:["y"],b1:["z"],b2:["w"],x:["x1"],y:["y1","y2","y3"],z:["z1","z2","z3"],w:["w1","w2","w3"]};
 const good=new Set(["A","B","a1","a2","b1","b2","x","y","z","w","x1","y1","z1","w1"]);
 const state=(id,t)=>({id,t,b:["P"]}), fake={terminal:s=>!graph[s.id],positionKey:s=>s.id,apply:(s,m)=>state(m.uci,s.t==="w"?"b":"w")};
 const options=async s=>graph[s.id].map(uci=>({uci,v:good.has(uci)?0:-1,m:{uci}}));
 const root=state("root","b"),candidates=await options(root);
 const scores=await P.evaluate(fake,root,[root],candidates,options);
 assert(scores.get("B")>scores.get("A"));assert.equal(await P.evaluate(fake,root,[root],candidates,options,1),null);
 let repeated=await P.evaluate(fake,root,[state("B","w"),root],candidates,options);assert.equal(repeated.get("B"),0);
 // Precision cannot override theoretical outcome, tactical safety, defended material or progress.
 const a={uci:"a",v:0,meta:[1,0,1,2,1,0,0,0,1,1,0,1,0]},b={...a,uci:"b",meta:a.meta.slice()};b.meta[12]=400;
 assert.equal(C.order([a,b])[0].uci,"b");
 for(const index of [0,6,8,9,10,11]){
  const bad={...b,meta:b.meta.slice()};bad.meta[index]=index===0?2:bad.meta[index]-1;
  // distance for a draw is ignored, so test decisive progress separately.
  if(index===0){assert.equal(C.order([{...a,v:1},{...bad,v:1}])[0].uci,"a")}
  else assert.equal(C.order([a,bad])[0].uci,"a")
 }
 assert.equal(C.order([a,{...b,v:-1}])[0].uci,"a");
 console.log("POLICY7_SYNTHETIC_PASS");
}
async function audit(){
 await synthetic();
 if(manifest.replyPolicy<7){console.log("Policy 7 corpus not yet active; synthetic regression only");return}
 let counts={roots:0,contests:0,scored:0,budgetFallback:0,changedReplies:0,baselinePressure:0,policy7Pressure:0},heldout={...counts};
 for(const filename of manifest.files){
  const theme=path.basename(filename,".json"),raw=read(manifest.cacheFiles[theme]);
  async function load(s){
   const facts=raw[R.positionKey(s)];assert(facts,"Missing audited precision fact "+R.fen(s));
   const legal=R.legal(s);return facts.map(([uci,san,w,d])=>{let m=legal.find(x=>x.uci===uci);assert(m);return {uci,san,w,d,m}})
  }
  const options=(s,h)=>A.options(R,s,h,load);
  for(const row of read(filename)){
   const local=Object.fromEntries(Object.keys(counts).map(k=>[k,0]));local.roots=1;
   let s=R.parse(row.fen),h=[s];
   for(const [f,best,moves] of row.states){
    assert.equal(R.fen(s),f);const legal=R.legal(s);
    if(s.t==="b"){
     const candidates=moves.map(([uci,san,v,meta])=>({uci,v,meta,m:legal.find(x=>x.uci===uci)}));
     const baseline=C.order(candidates.map(a=>({...a,meta:a.meta.slice(0,12)})));
     const tier=C.rank(baseline[0]).slice(0,8).join("|");
     const group=baseline.filter(a=>C.rank(a).slice(0,8).join("|")===tier);
     const contested=group.length>1&&s.b.some(p=>p==="P"||p==="p");
     const scores=contested?await P.evaluate(R,s,h,group,options):new Map();
     for(const a of candidates)assert.equal(a.meta[12],scores?.get(a.uci)??0,row.id+" "+f+" "+a.uci);
     assert.equal(C.order(candidates)[0].uci,best,row.id+" ranking");
     if(contested){local.contests++;if(!scores)local.budgetFallback++;else{local.scored++;local.changedReplies+=Number(best!==baseline[0].uci);local.baselinePressure+=scores.get(baseline[0].uci);local.policy7Pressure+=scores.get(best);assert(scores.get(best)>=scores.get(baseline[0].uci))}}
    }
    s=R.apply(s,legal.find(m=>m.uci===best));h.push(s)
   }
   for(const k of Object.keys(counts))counts[k]+=local[k];
   if(BigInt("0x"+crypto.createHash("sha256").update(row.id).digest("hex"))%5n===0n)for(const k of Object.keys(heldout))heldout[k]+=local[k]
  }
 }
 assert.equal(counts.roots,manifest.count);
 assert(counts.scored>0&&counts.changedReplies>0&&counts.policy7Pressure>counts.baselinePressure,"Policy 7 must improve at least one measured tied reply");
 const report=read("release-report.json");if(process.argv.includes("--migration-benchmark")){report.benchmark=counts;report.heldout=heldout;fs.writeFileSync(path.join(__dirname,"release-report.json"),JSON.stringify(report,null,2)+"\n")}for(const k of Object.keys(counts)){if(k!=="roots")assert.equal(counts[k],report.benchmark[k]||0,k);assert.equal(heldout[k],report.heldout[k]||0,"subset "+k)}
 console.log("KPKP_POLICY7_PARITY_PASS",JSON.stringify({counts,fixedHashSubset:heldout}));
}
audit().catch(e=>{console.error(e);process.exitCode=1});
