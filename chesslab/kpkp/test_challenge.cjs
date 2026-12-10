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

if(manifest.replyPolicy>=3){const R=require("./rules.js").Rules;let r=manifest.files.flatMap(read).find(x=>x.id==="KPKP-e1049d10402a");assert.deepEqual(r.pv.slice(0,4),["e6e7","b4b3","e7e8q","b3b2"]);for(const p of manifest.files.flatMap(read)){let s=R.parse(p.fen);for(let [f,best,moves] of p.states){let ms=R.legal(s);if(s.t==="b")for(let [u,san,v,meta] of moves){let m=ms.find(x=>x.uci===u),next=R.apply(s,m);if(!meta[1])assert.deepEqual(C.raceMetrics(R,s,m,next,null),meta.slice(6),p.id+" "+u)}s=R.apply(s,ms.find(x=>x.uci===best))}}console.log("PASS: race priority fixture and Python/JavaScript promotion metrics")}
