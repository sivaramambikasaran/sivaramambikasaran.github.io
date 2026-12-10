const assert=require("node:assert/strict"),R=require("./rules.js").Rules,A=require("./adjudication.js").Adjudication;
const play=(s,u)=>{let m=R.legal(s).find(x=>x.uci===u);assert.ok(m,u);return R.apply(s,m)};
async function main(){
 let s=R.parse("7k/8/8/8/8/8/8/KQ6 w - - 0 1"),h=[s];
 for(let i=0;i<2;i++)for(let u of ["a1a2","h8g8","a2a1","g8h8"]){s=play(s,u);h.push(s)}
 assert.equal(R.positionKey(s),R.positionKey(h[0]));assert.equal(R.terminal(s,h).text,"Threefold repetition claimed.");assert.equal(R.terminal(s,[s]),null);
 assert.equal(await A.value(R,s,h,2,10,()=>{throw Error("terminal must not query")}),0);
 assert.equal(await A.value(R,s,[s],2,10,()=>{throw Error("fresh must not query")}),1);
 let b=R.parse("7k/8/5KQ1/8/8/8/8/8 w - - 99 1"),mate=R.legal(b).find(m=>R.san(b,m).endsWith("#"));assert.ok(mate);
 let m=R.apply(b,mate);assert.equal(m.half,100);assert.equal(R.terminal(m,[b,m]).v,1);
 assert.equal(await A.value(R,m,[b,m],-2,0,()=>{throw Error("mate must not query")}),-1);
 // Synthetic raw probe at rounded boundary: only mate in one preserves win.
 let loads=0;const load=async z=>{loads++;return R.legal(z).map(m=>({m,uci:m.uci,w:-2,d:0}))};
 assert.equal(await A.value(R,b,[b],2,1,load),1);assert.equal(loads,1);
 let noMate=R.parse("7k/8/8/8/8/8/8/KQ6 w - - 99 1");
 assert.equal(await A.value(R,noMate,[noMate],2,1,load),0);
 // On an uncached winning branch prefer a faster safe continuation.
 let root=R.parse("8/8/2P5/8/5p2/K4k2/8/8 w - - 0 1");
 let choices=R.legal(root).map(m=>({m,uci:m.uci,v:1,dtz:m.uci==="c6c7"?1:30}));
 assert.equal(A.order(R,root,choices,[root])[0].uci,"c6c7");
 console.log("PASS: same-position/different-history repetition, mate precedence, rounded-clock boundary and winning progress order");
}
main().catch(e=>{console.error(e);process.exitCode=1});
