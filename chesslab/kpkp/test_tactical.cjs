const assert=require("node:assert/strict"),R=require("./rules.js").Rules,T=require("./tactical.js").Tactical,C=require("./challenge.js").Challenge;
const play=(s,u)=>{let m=R.legal(s).find(x=>x.uci===u);assert.ok(m,u);return R.apply(s,m)};
const options=s=>T.batch(R,s,R.legal(s));
let s=R.parse("3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1");
for(let [white,black] of [["e6e7","b4b3"],["e7e8q","b3b2"]]){
 s=play(s,white);let scores=options(s),ranked=C.order(scores.map(x=>{let m=R.legal(s).find(y=>y.uci===x.uci),n=R.apply(s,m),end=R.terminal(n,[s,n]);return {uci:x.uci,v:-1,meta:[1,Number(!!end),1,1,1,0,...C.raceMetrics(R,s,m,n,end),...C.retention(R,n,end),x.score]}}));
 assert.equal(ranked[0].uci,black);s=play(s,black);
}
s=play(s,"e8e1");let scores=options(s),q=scores.find(x=>x.uci==="b2b1q");
for(let k of ["a3a2","a3a4","a3b3"])assert.ok(scores.find(x=>x.uci===k).score>q.score);
assert.equal(q.score,-900);
let defended=R.parse("7K/8/8/8/8/8/kp6/4Q3 b - - 0 1");
let promoted=play(defended,"b2b1q"),capture=play(promoted,"e1b1"),recapture=play(capture,"a2b1");
assert.equal(T.evaluate(capture),-900);assert.equal(T.evaluate(recapture),0);
assert.equal(T.search(R,capture,1,0).score,0,"legal recapture restores material balance");
assert.equal(T.search(R,capture,0,2).score,0,"quiescence includes recapture");
let sacrificed={uci:"sac",v:0,meta:[1,0,1,5,1,0,0,0,0,0,0]},passive={uci:"pass",v:0,meta:[1,0,1,5,1,0,0,0,1,1,-800]};
assert.equal(C.order([passive,sacrificed])[0].uci,"sac");
assert.equal(C.order([passive,{...sacrificed,v:-1}])[0].uci,"pass");
let mate=R.parse("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1");assert.equal(T.search(R,mate).score,-100000);
let stalemate=R.parse("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1");assert.equal(T.search(R,stalemate).score,0);
console.log(JSON.stringify({fixture:scores,recapture:T.search(R,capture,1,0),tests:"PASS"}));
