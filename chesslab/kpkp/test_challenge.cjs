const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),C=require("./challenge.js").Challenge;
const read=f=>JSON.parse(fs.readFileSync(path.join(__dirname,f),"utf8")),manifest=read("manifest.json");
const m=(uci,v,meta)=>({uci,v,meta});
assert.equal(C.order([m("a",0,[1,0,1,2,1,0]),m("b",1,[1,0,2,2,1,0])])[0].uci,"b");
assert.equal(C.order([m("a",-1,[1,0,1,5,1,0]),m("b",-1,[9,0,5,5,1,0])])[0].uci,"b");
assert.equal(C.order([m("a",0,[1,1,0,0,1,0]),m("b",0,[1,0,5,5,1,0])])[0].uci,"b");
assert.equal(C.order([m("a",0,[1,0,4,5,1,0]),m("b",0,[1,0,1,5,1,0])])[0].uci,"b");
assert.equal(C.order([m("passive",-1,[40,0,1,6,1,0,0,0]),m("advance",-1,[1,0,3,6,1,0,2,0])])[0].uci,"advance");
assert.equal(C.order([m("bad-push",-1,[1,0,1,6,1,0,3,0]),m("draw",0,[1,0,3,6,1,0,0,0])])[0].uci,"draw");
let n=0;if(manifest.replyPolicy>=2)for(let r of manifest.files.flatMap(read))for(let [f,best,moves] of r.states)if(f.split(" ")[1]==="b"){let order=C.order(moves.map(x=>m(x[0],x[2],x[3])));assert.equal(order[0].uci,best,r.id+" "+f);n++}
console.log("PASS: result priority, loss delay, continued resistance, scarce correct replies; audited Black states:",n);

if(manifest.replyPolicy>=3){const R=require("./rules.js").Rules;let r=manifest.files.flatMap(read).find(x=>x.id==="KPKP-e1049d10402a");assert.deepEqual(r.pv.slice(0,4),["e6e7","b4b3","e7e8q","b3b2"]);for(const p of manifest.files.flatMap(read)){let s=R.parse(p.fen);for(let [f,best,moves] of p.states){let ms=R.legal(s);if(s.t==="b")for(let [u,san,v,meta] of moves){let m=ms.find(x=>x.uci===u),next=R.apply(s,m);if(!meta[1])assert.deepEqual(C.raceMetrics(R,s,m,next,null),meta.slice(6,8),p.id+" "+u)}s=R.apply(s,ms.find(x=>x.uci===best))}}console.log("PASS: race priority fixture and Python/JavaScript promotion metrics")}

// Real user fixture: promotion is legal but Qxb1 wins the piece immediately.
{const R=require("./rules.js").Rules;let s=R.parse("3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1");
for(let u of ["e6e7","b4b3","e7e8q","b3b2","e8e1"]){let m=R.legal(s).find(x=>x.uci===u);assert.ok(m,u);s=R.apply(s,m)}
const candidates=R.legal(s).map(m=>{let next=R.apply(s,m),end=R.terminal(next,[s,next]),meta=[1,Number(!!end),1,1,1,0,...C.raceMetrics(R,s,m,next,end),...C.retention(R,next,end)];return {uci:m.uci,v:-1,meta}});
let q=candidates.find(x=>x.uci==="b2b1q"),best=C.order(candidates)[0];assert.equal(q.meta[8],0);assert.equal(best.meta[8],1);assert.ok(!best.uci.startsWith("b2b1"));assert.equal(C.order([q,{...best,v:-2}])[0].uci,q.uci);
console.log("PASS: actual Qe1 fixture avoids hanging promotion among equal WDL candidates",best.uci);}
if(manifest.replyPolicy>=4){const R=require("./rules.js").Rules;for(let p of manifest.files.flatMap(read)){let s=R.parse(p.fen);for(let [f,best,moves] of p.states){let ms=R.legal(s);if(s.t==="b")for(let [u,san,v,meta] of moves){let m=ms.find(x=>x.uci===u);assert.deepEqual(C.retention(R,R.apply(s,m),!!meta[1]),meta.slice(8,10),p.id+" "+u)}s=R.apply(s,ms.find(x=>x.uci===best))}}}

if(manifest.replyPolicy>=6){const R=require("./rules.js").Rules;let count=0;
 for(const p of manifest.files.flatMap(read)){let s=R.parse(p.fen);for(const [f,best,moves] of p.states){let ms=R.legal(s);if(s.t==="b")for(const [u,san,v,meta] of moves){let m=ms.find(x=>x.uci===u);assert.equal(meta.length,manifest.replyPolicy>=7?13:12);assert.equal(C.defendedRetention(R,R.apply(s,m),!!meta[1]),meta[11],p.id+" "+u);count++}s=R.apply(s,ms.find(x=>x.uci===best))}}
 console.log("PASS: independent JS/Python defended retention agreement on",count,"Black candidates");
}
