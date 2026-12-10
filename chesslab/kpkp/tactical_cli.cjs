// Shared deterministic tactical evaluator for offline generation and audit.
const readline=require("node:readline"),R=require("./rules.js").Rules,T=require("./tactical.js").Tactical;
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
rl.on("line",line=>{try{let x=JSON.parse(line),s=R.parse(x.fen),result;if(x.moves){let legal=R.legal(s);result=T.batch(R,s,x.moves.map(u=>{let m=legal.find(m=>m.uci===u);if(!m)throw Error("illegal "+u);return m}))}else result=T.search(R,s,x.depth,x.qdepth,x.limit);console.log(JSON.stringify({result}))}catch(e){console.log(JSON.stringify({error:e.message}))}});
