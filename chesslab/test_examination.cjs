"use strict";
const assert=require("node:assert/strict"),E=require("./examination.js").Examination;
const a=[{uci:"a",san:"a7",v:1},{uci:"b",san:"Kh5",v:0},{uci:"c",san:"Kh7",v:-1},{uci:"d",san:"Kg6",v:1}];
const loss=E.decision(1,"Kh5",a,"b");
assert.deepEqual(loss,{ply:1,san:"Kh5",before:1,after:0,alternatives:["a7","Kg6"]});
const later=E.decision(3,"Kh7",a.map(x=>({...x,v:-1})),"c");
assert.equal(later.before,-1);assert.equal(later.after,-1);
let r=E.summarize(1,0,[loss,later],1200);assert.equal(r.success,false);assert.equal(r.errors,1);assert.deepEqual(r.first,loss);
r=E.summarize(0,1,[E.decision(1,"a7",a,"a")],1);assert(r.success&&r.perfect);
r=E.summarize(0,0,[loss],1);assert(r.success&&!r.perfect);
assert.throws(()=>E.decision(1,"?",a,"unknown"));assert.throws(()=>E.decision(1,"?",[{uci:"a",v:null}],"a"));
console.log("EXAMINATION_LEDGER_PASS");

if(process.argv.includes("kpk")){
 const fs=require("node:fs"),path=require("node:path"),C=require("./v02/core.js")();
 const T=Object.fromEntries(["P","Q","R"].map(k=>[k,fs.readFileSync(path.join(__dirname,"v02","table-"+k+".js"),"utf8").split("'")[1]]));
 const rows=JSON.parse(fs.readFileSync(path.join(__dirname,"v02","positions.json"),"utf8"));
 function run(p,bad){
  let s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind},half=0,seen=new Map(),key=s=>s.kind+":"+C.encode(s),ledger=[];
  for(let i=0;i<500;i++){
   let result=null;
   if(!s||["B","N"].includes(s.kind))result=0;
   else if(!C.legal(s).length)result=C.checked(s)?(p.t?-1:1):0;
   else if(half>=100||(seen.get(key(s))||0)>=2)result=0;
   if(result!==null)return E.summarize(p.t?0:1,result,ledger,0);
   seen.set(key(s),(seen.get(key(s))||0)+1);let m;
   if(s.t===p.t){
    let a=E.kpkOptions(C,T,s,p.t,half,seen),best=Math.max(...a.map(x=>x.v));
    m=i===0&&bad?a.find(x=>x.v<best)?.m:C.best(s,T);
    if(!m)return null;
    ledger.push(E.decision(i+1,C.san(s,m),a,m.uci));
   }else m=E.kpkReply(C,T,s,p.t,half,seen,p.replyPolicy);
   assert(m,p.id);half=s.kind==="P"&&m.f===s.p||!m.s?0:half+1;s=m.s;
  }
  throw Error("Nonterminal "+p.id);
 }
 let good=0,bad=0,loss=0,draw=0;
 for(const p of rows){
  const a=run(p,false),b=run(p,true);
  assert(a.success&&a.perfect,p.id);good++;
  if(b){assert.equal(b.first.ply,1,p.id);assert(!b.success,p.id);bad++;if(b.result===-1)loss++;else if(b.result===0)draw++}
 }
 assert.equal(good,rows.length);assert.equal(bad,rows.length);assert.equal(loss+draw,bad);
 console.log("KPK_EXAM_CORPUS_PASS",JSON.stringify({good,bad,loss,draw}));
}
