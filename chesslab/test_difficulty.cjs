"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const D=require("./difficulty.js"),read=p=>JSON.parse(fs.readFileSync(path.join(__dirname,p),"utf8"));
const good={good:true},bad={good:false},pawn={good:true,pawn:true},promotion={good:true,pawn:true,promo:"n"};
const row=(key,moves,pawn=true)=>({key,moves,pawn});
const a=D.summarize([row("a",[pawn,bad,bad,bad]),row("b",[good,bad]),row("b",[good,bad]),row("c",[good]),row("d",[promotion,{good:false,promo:"q"}]),row("postpawn",[good,bad],false)]);
assert.equal(a.critical,3);assert.equal(a.longest,2);assert.equal(a.pawnCritical,2);assert.equal(a.underpromotion,1);assert.equal(a.choices,3);assert.equal(a.scarcity,4);
assert.equal(a.score,14);assert.equal(a.level,"advanced");assert(D.matches(a,"only-move"));assert(D.matches(a,"underpromotion"));
assert.equal(D.summarize([row("forced",[good]),row("mate",[good,bad],false)]).score,0);
assert.throws(()=>D.summarize([row("invalid",[bad])]));
const many=D.summarize(Array.from({length:9},(_,i)=>row(String(i),[good,bad,bad,bad])));
assert.equal(many.level,"master");assert(D.matches(many,"precision"));
function verify(rows,fn,course){
 const counts=Object.fromEntries(D.levels.map(l=>[l,0]));
 const collections=Object.fromEntries(["only-move","precision","promotion","underpromotion","master"].map(c=>[c,0]));
 for(const p of rows){const m=fn(p);assert(Number.isFinite(m.score)&&m.score>=0);assert(m.longest<=m.critical&&m.critical<=m.choices);assert(m.critical>=1,p.id);assert.deepEqual(m,fn(p));counts[m.level]++;for(const c of Object.keys(collections))collections[c]+=Number(D.matches(m,c))}
 assert.equal(Object.values(counts).reduce((a,b)=>a+b,0),rows.length);
 assert(counts.expert>0&&counts.master>0);console.log("DIFFICULTY_PASS",course,JSON.stringify({counts,collections}));
}
const scope=process.argv[2]||"all";
if(scope==="all"||scope==="kpk"){
 const C=require("./v02/core.js")(),T={};for(const k of ["P","Q","R"])T[k]=vm.runInNewContext(fs.readFileSync(path.join(__dirname,"v02","table-"+k+".js"),"utf8")+";TABLE_"+k);
 const rows=read("v02/positions.json");assert.equal(rows.length,200);verify(rows,p=>D.fromKpk(p,C,T),"kpk");
}
if(scope==="all"||scope==="kpkp"){
 const m=read("kpkp/manifest.json"),rows=m.files.flatMap(f=>read("kpkp/"+f));assert.equal(rows.length,m.count);
 verify(rows,p=>{let distinct=new Set(),critical=0;for(const [fen,,moves] of p.states){const fields=fen.split(" ");if(fields[1]!=="w"||!/[Pp]/.test(fields[0]))continue;const key=fields.slice(0,4).join(" ");if(distinct.has(key))continue;distinct.add(key);if(moves.length>1&&moves.filter(a=>a[2]===p.objective).length===1)critical++}
 const a=D.fromKpkp(p);assert.equal(a.critical,critical,p.id);return a},"kpkp");
}
