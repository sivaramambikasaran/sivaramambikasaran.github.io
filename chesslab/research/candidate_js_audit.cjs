"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),D=require("../difficulty.js");
const course=process.argv[2],stage=process.argv[3],read=p=>JSON.parse(fs.readFileSync(path.join(stage,p),"utf8")),rows=read("candidates.json");
async function audit(){
 if(course==="kpk"){
  const dir=path.join(__dirname,"../v02"),C=require(path.join(dir,"core.js"))(),T=Object.fromEntries(["P","Q","R"].map(k=>[k,fs.readFileSync(path.join(dir,"table-"+k+".js"),"utf8").split("'")[1]]));
  for(const {record:p,profile} of rows){
   assert.deepEqual(D.fromKpk(p,C,T),profile);
   let s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind},seen=new Map();
   for(const x of p.pv){const k=s.kind+":"+C.encode(s);seen.set(k,(seen.get(k)||0)+1);let m=s.t===p.t?C.best(s,T):C.challenge7(s,T,seen);assert.equal(m.uci,x.uci,p.id);s=m.s}
  }
 }else{
  const R=require("../kpkp/rules.js").Rules,C=require("../kpkp/challenge.js").Challenge,P=require("../kpkp/precision.js").Precision,A=require("../kpkp/adjudication.js").Adjudication,raw=read("cache.json");
  async function load(s){const facts=raw[R.positionKey(s)];assert(facts,"Missing raw "+R.fen(s));const legal=R.legal(s);return facts.map(([uci,san,w,d])=>{const m=legal.find(x=>x.uci===uci);assert(m);return {uci,san,w,d,m}})}
  for(const {record:r,profile} of rows){
   assert.deepEqual(D.fromKpkp(r),profile);
   let s=R.parse(r.fen),h=[s];
   for(const [f,best,moves] of r.states){
    assert.equal(R.fen(s),f);const legal=R.legal(s);
    assert.deepEqual(legal.map(x=>x.uci).sort(),moves.map(x=>x[0]).sort());
    if(s.t==="b"){
     const candidates=moves.map(([uci,san,v,meta])=>({uci,v,meta,m:legal.find(x=>x.uci===uci)}));
     const baseline=C.order(candidates.map(a=>({...a,meta:a.meta.slice(0,12)}))),tier=C.rank(baseline[0]).slice(0,8).join("|"),group=baseline.filter(a=>C.rank(a).slice(0,8).join("|")===tier);
     const scores=group.length>1&&s.b.some(p=>p==="P"||p==="p")?await P.evaluate(R,s,h,group,(x,y)=>A.options(R,x,y,load)):new Map();
     for(const a of candidates)assert.equal(a.meta[12],scores?.get(a.uci)??0,r.id+" "+f+" "+a.uci);
     assert.equal(C.order(candidates)[0].uci,best,r.id);
    }
    s=R.apply(s,legal.find(m=>m.uci===best));h.push(s)
   }
   assert(R.terminal(s,h),r.id);
  }
 }
 const report={course,profiles:rows.length,referencePolicyParity:true};
 fs.writeFileSync(path.join(stage,"js-audit.json"),JSON.stringify(report,null,2)+"\n");
 console.log("CANDIDATE_JS_AUDIT",JSON.stringify(report))
}
audit().catch(e=>{console.error(e);process.exitCode=1});
