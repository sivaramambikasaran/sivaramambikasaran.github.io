"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),crypto=require("node:crypto"),C=require("./core.js")(),D=require("../difficulty.js");
const T=Object.fromEntries(["P","Q","R"].map(k=>[k,fs.readFileSync(path.join(__dirname,"table-"+k+".js"),"utf8").split("'")[1]]));
const rows=JSON.parse(fs.readFileSync(path.join(__dirname,"positions.json"),"utf8"));
const totals={roots:0,contests:0,scored:0,fallback:0,changedReplies:0,baselinePressure:0,policy7Pressure:0,baselineCritical:0,policy7Critical:0,baselinePlies:0,policy7Plies:0,improvedRoots:0,worsenedRoots:0,unchangedRoots:0},subset={...totals};
function run(p,newPolicy,stats){
 let s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind},seen=new Map(),half=0,pv=[],end="";
 for(let i=0;i<500;i++){
  if(!s||["B","N"].includes(s.kind)){end="draw";break}
  let k=s.kind+":"+C.encode(s),n=(seen.get(k)||0)+1;seen.set(k,n);
  if(n===3||half>=100){end="draw";break}
  if(!C.legal(s).length){end=C.checked(s)?"mate":"draw";break}
  let m;
  if(s.t===p.t)m=C.best(s,T);
  else if(!newPolicy)m=C.challenge(s,T,seen);
  else{
   const a=C.precisionChoice(s,T,seen);m=a.m;
   assert.equal(C.challenge7(s,T,seen).uci,m.uci);
   assert.deepEqual(C.challengeRank(s,m,T,seen).slice(0,2),C.challengeRank(s,C.challenge(s,T,seen),T,seen).slice(0,2));
   if(a.contested){stats.contests++;if(a.fallback)stats.fallback++;else{stats.scored++;stats.changedReplies+=Number(a.changed);stats.baselinePressure+=a.baselineScore;stats.policy7Pressure+=a.score;assert(a.score>=a.baselineScore)}}
   if(a.contested){const limited=C.precisionChoice(s,T,seen,0);if(limited.fallback)assert.equal(limited.m.uci,C.challenge(s,T,seen).uci)}
  }
  assert(m&&C.optimal(s,T).some(x=>x.uci===m.uci),p.id+" exact outcome");
  pv.push({uci:m.uci,san:C.san(s,m)});half=s.kind==="P"&&m.f===s.p||!m.s?0:half+1;s=m.s
 }
 assert.equal(end,p.t?"draw":"mate",p.id+" terminal");
 if(newPolicy&&p.replyPolicy===7)assert.deepEqual(pv,p.pv,p.id+" runtime/reference");
 return {pv,critical:D.fromKpk({...p,pv},C,T).critical}
}
for(const p of rows){
 const stats=Object.fromEntries(Object.keys(totals).map(k=>[k,0]));
 const old=run(p,false,stats),next=run(p,true,stats);
 stats.roots=1;stats.baselineCritical=old.critical;stats.policy7Critical=next.critical;stats.baselinePlies=old.pv.length;stats.policy7Plies=next.pv.length;
 stats[next.critical>old.critical?"improvedRoots":next.critical<old.critical?"worsenedRoots":"unchangedRoots"]=1;
 for(const k of Object.keys(totals))totals[k]+=stats[k];
 if(BigInt("0x"+crypto.createHash("sha256").update(p.id).digest("hex"))%5n===0n)for(const k of Object.keys(subset))subset[k]+=stats[k];
}
assert.equal(totals.roots,200);assert(totals.changedReplies>0&&totals.policy7Pressure>totals.baselinePressure);assert(totals.policy7Critical>=totals.baselineCritical,"Corpus-wide critical decision count regressed");
const report={policy:7,budget:256,depth:2,totals,fixedHashSubset:subset};
fs.writeFileSync(path.join(__dirname,"precision-benchmark.json"),JSON.stringify(report,null,2)+"\n");
console.log("KPK_POLICY7_PASS",JSON.stringify(report));
