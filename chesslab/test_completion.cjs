"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),E=require("./completion.js").Completion;
const read=f=>JSON.parse(fs.readFileSync(path.join(__dirname,f),"utf8"));
const base={pieces:["K","k","Q","q"],goal:0,values:[...Array(14).fill(0),...Array(9).fill(-1)],learnerTurn:true,checked:false,played:4,terminal:false,full:false};
assert.deepEqual(E.classify(base),{kind:"balanced-draw",goal:0,good:14,total:23});
for(const update of [{full:true},{terminal:true},{checked:true},{learnerTurn:false},{played:0},{pieces:["K","k","Q","p"]},{pieces:["K","k","Q","r"]},{values:[0,-1,-1]},{values:[1,...base.values]},{values:[null,...base.values]}])assert.equal(E.classify({...base,...update}),null);
assert.equal(E.classify({...base,goal:1,pieces:["K","k","R"],values:[1,1,1,1,1,0]}).kind,"conversion");
assert.equal(E.classify({...base,goal:1,pieces:["K","k","Q","q"],values:Array(12).fill(1)}),null);
const scope=process.argv[2]||"all";
function report(course,rows,fn){
 let shortened=0,original=0,checkpoints=0,draw=0,conversion=0;
 for(const p of rows){
  let c=fn(p);original+=p.pv.length;
  if(c){assert(c.ply>=2&&c.ply<p.pv.length);assert.equal(c.goal,p.objective??(p.t?0:1));assert.equal(c.ply%2,0);checkpoints++;if(c.kind==="balanced-draw")draw++;else conversion++}
  shortened+=c?.ply??p.pv.length;
 }
 assert(checkpoints>0&&shortened<original);
 console.log("COMPLETION_PASS",course,JSON.stringify({roots:rows.length,checkpoints,draw,conversion,original,shortened,saved:original-shortened}));
}
if(scope==="all"||scope==="kpk"){
 const C=require("./v02/core.js")(),T=Object.fromEntries(["P","Q","R"].map(k=>[k,fs.readFileSync(path.join(__dirname,"v02","table-"+k+".js"),"utf8").split("'")[1]]));
 report("kpk",read("v02/positions.json"),p=>{
  let s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind},first=null;
  for(let i=0;i<p.pv.length;i++){
   let ctx={played:i,terminal:false,full:false},c=E.fromKpk(C,T,s,p,ctx);
   assert.equal(E.fromKpk(C,T,s,p,{...ctx,full:true}),null);
   if(c&&!first)first={...c,ply:i};
   const m=C.legal(s).find(x=>x.uci===p.pv[i].uci);assert(m,p.id);s=m.s;
  }return first
 })
}
if(scope==="all"||scope==="kpkp"){
 const R=require("./kpkp/rules.js").Rules,m=read("kpkp/manifest.json"),rows=m.files.flatMap(f=>read("kpkp/"+f));
 report("kpkp",rows,p=>{
  let first=null;
  for(let i=0;i<p.states.length;i++){
   const [f,,opts]=p.states[i],s=R.parse(f),a=opts.map(x=>({uci:x[0],v:x[2]})),ctx={played:i,terminal:false,full:false};
   const c=E.fromKpkp(R,s,p.objective,a,ctx);
   assert.equal(E.fromKpkp(R,s,p.objective,a,{...ctx,full:true}),null);
   if(c&&!first)first={...c,ply:i};
  }
  if(p.id==="KPKP-4bc420130d75")assert.deepEqual(first,{kind:"balanced-draw",goal:0,good:14,total:23,ply:4});
  return first
 })
}
