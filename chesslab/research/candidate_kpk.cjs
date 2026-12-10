"use strict";
// Research only: create candidates in a separate staging directory.
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const ROOT=path.join(__dirname,"../v02"),C=require(path.join(ROOT,"core.js"))(),D=require("../difficulty.js");
const T=Object.fromEntries(["P","Q","R"].map(k=>[k,fs.readFileSync(path.join(ROOT,"table-"+k+".js"),"utf8").split("'")[1]]));
const old=JSON.parse(fs.readFileSync(path.join(ROOT,"positions.json"),"utf8"));
assert(old.every(p=>p.replyPolicy===7));
const out=path.resolve(process.argv[2]||"candidate-stage/kpk"),limit=Number(process.argv[3]||6000);
assert(Number.isInteger(limit)&&limit>0);fs.mkdirSync(out,{recursive:true});
const identity=s=>s.kind+":"+C.encode(s);
const signature=s=>{
 const a=[s.w,s.b,s.p].join(","),b=[s.w^7,s.b^7,s.p^7].join(",");
 return a<b?a:b;
};
const state=p=>({w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind});
const good=(s,ms)=>ms.filter(m=>(C.score(m.s,T)>1)===(C.score(s,T)>1));
const options=(s,ms)=>ms.map(m=>[m.uci,C.san(s,m),C.score(m.s,T)>1]);
const clock=(s,m,h)=>s.kind==="P"&&m.f===s.p||!m.s?0:h+1;
const occupied=new Set(old.map(p=>signature(state(p))));
for(const p of old){let s=state(p);for(const step of p.pv){
 if(s.kind==="P")occupied.add(signature(s));
 s=C.legal(s).find(m=>m.uci===step.uci).s;
}}
function reference(root){
 let s=root,seen=new Map(),half=0,pv=[],audit=[],family=[],end="";
 for(let i=0;i<=220;i++){
  if(!s||["B","N"].includes(s.kind)){end="draw";break}
  const ms=C.legal(s);
  if(!ms.length){end=C.checked(s)?"checkmate":"stalemate";break}
  const k=identity(s),n=(seen.get(k)||0)+1;seen.set(k,n);
  if(n>=3){end="draw by threefold repetition";break}
  if(half>=100){end="draw by fifty-move rule";break}
  if(i===220)return null;
  const m=s.t===root.t?C.best(s,T):C.challenge7(s,T,seen);
  if(!m||!good(s,ms).some(a=>a.uci===m.uci))return null;
  if(s.kind==="P"&&s.t===root.t&&family.length<6)family.push(signature(s));
  audit.push({fen:C.fen(s),moves:options(s,ms)});
  pv.push({uci:m.uci,san:C.san(s,m)});half=clock(s,m,half);s=m.s;
 }
 if((end==="checkmate")!==(root.t===0))return null;
 const ms=C.legal(root),opt=good(root,ms),other={...root,t:1-root.t};
 const tempo=C.valid(other)&&(C.score(root,T)>1)!==(C.score(other,T)>1);
 const theme=root.t?"defence":tempo?"tempo":opt[0].f===root.p?"pawn":"king";
 const tags=[theme];if(tempo&&theme!=="tempo")tags.push("tempo");
 if([0,7].includes(C.x(root.p)))tags.push("rook-pawn");
 const record={id:"KPK-"+C.encode(root),...root,fen:C.fen(root),theme,tags,tempo,
  plies:root.t?null:C.score(root,T)-2,solution:C.san(root,opt[0]),
  moves:options(root,ms).map(([uci,san,win])=>({uci,san,win})),pv,terminal:end,replyPolicy:7};
 const profile=D.fromKpk(record,C,T);record.difficulty=profile.level;
 return {record,profile,audit,family:[...new Set(family)]};
}
// All correct learner continuations against deterministic Policy 7 replies.
// Reject a witness of an early escape, or any unresolved node-budget exhaustion.
function screen(root,required){
 let nodes=0;const proof=new Map(),budget=512,horizon=16;
 function visit(s,seen,half,left,need){
  if(need<=0)return true;
  if(!s||s.kind!=="P"||half>=100)return false;
  const ms=C.legal(s);if(!ms.length)return false;
  const k=identity(s),n=(seen.get(k)||0)+1;if(n>=3)return false;
  if(++nodes>budget)throw Error("budget");
  const h=new Map(seen);h.set(k,n);
  const correct=good(s,ms);if(!correct.length)throw Error("missing outcome");
  proof.set(k,{fen:C.fen(s),moves:options(s,ms)});
  if(s.t!==root.t){
   const m=C.challenge7(s,T,h);
   return !!m&&visit(m.s,h,clock(s,m,half),left,need);
  }
  if(left===0)return false;
  if(n===1&&ms.length>1&&correct.length===1)need--;
  if(need<=0)return true;
  return correct.every(m=>visit(m.s,h,clock(s,m,half),left-1,need));
 }
 try{return {pass:visit(root,new Map(),0,horizon,required),nodes,required,horizon,budget,proof:[...proof.values()]}}
 catch(e){if(e.message!=="budget")throw e;return {pass:false,unresolved:true,nodes,required,horizon,budget}}
}
const pool=[[],[]];
for(let i=0;i<C.SIZE;i++){
 const s=C.decode(i,"P"),v=C.score(s,T);
 if(!v||(v>1)!==(s.t===0)||C.x(s.p)>3||C.y(s.p)>5||occupied.has(signature(s)))continue;
 const ms=C.legal(s);if(ms.length<3||good(s,ms).length!==1)continue;
 pool[s.t].push({s,order:(Math.imul(i,2654435761)^0x73ab412d)>>>0});
}
const stats={eligible:pool.map(a=>a.length),examined:0,referenceRejected:0,profileRejected:0,escapeRejected:0,budgetRejected:0,passed:0};
const candidates=[];
for(const group of pool){
 group.sort((a,b)=>a.order-b.order);
 const used=new Set();
 for(const {s} of group){
  if(used.has(signature(s)))continue;
  if(used.size>=Math.ceil(limit/2))break;
  used.add(signature(s));stats.examined++;
  const a=reference(s);if(!a){stats.referenceRejected++;continue}
  if(!["expert","master"].includes(a.profile.level)){stats.profileRejected++;continue}
  const proof=screen(s,a.profile.level==="master"?7:4);
  if(!proof.pass){stats[proof.unresolved?"budgetRejected":"escapeRejected"]++;continue}
  stats.passed++;a.screen=proof;candidates.push(a);
 }
}
const kept=[],families=new Set(),counts={};
candidates.sort((a,b)=>b.profile.score-a.profile.score||b.profile.longest-a.profile.longest||a.record.id.localeCompare(b.record.id));
for(const a of candidates){
 const stratum=a.profile.level+":"+(a.record.t?"draw":"win");
 // Pilot cap, not a quota. Preserve both objectives when eligible.
 if((counts[stratum]||0)>=6||a.family.some(f=>families.has(f)))continue;
 counts[stratum]=(counts[stratum]||0)+1;
 a.family.forEach(f=>families.add(f));kept.push(a);
}
const report={course:"kpk",policy:7,metric:1,sourceRoots:old.length,limit,...stats,selected:counts,shortlisted:kept.length};
fs.writeFileSync(path.join(out,"candidates.json"),JSON.stringify(kept)+"\n");
fs.writeFileSync(path.join(out,"generation.json"),JSON.stringify(report,null,2)+"\n");
console.log("KPK_CANDIDATES",JSON.stringify(report));
