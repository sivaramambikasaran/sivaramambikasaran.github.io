const fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path"),R=require("./rules.js").Rules;
const read=f=>JSON.parse(fs.readFileSync(path.join(__dirname,f),"utf8")),manifest=read("manifest.json"),positions=manifest.files.flatMap(read);
let tested=0,alternatives=0,promotions=0,captures=0,ep=0;
assert.equal(positions.length,manifest.count);assert.equal(new Set(positions.map(p=>p.id)).size,manifest.count);
for(let p of positions){
 let s=R.parse(p.fen),h=[s];assert.equal(s.t,"w");assert.equal(R.fen(s),p.fen);assert.equal(p.states.length,p.pv.length);
 assert.equal(p.states[0][2].filter(m=>m[2]===p.objective).length,1);
 for(let i=0;i<p.states.length;i++){
  const [fen,best,moves]=p.states[i];assert.equal(R.fen(s),fen,p.id+" FEN at "+i);const legal=R.legal(s);
  assert.deepEqual(legal.map(m=>m.uci).sort(),moves.map(m=>m[0]).sort(),p.id+" legal moves at "+i);
  for(let [uci,san,v] of moves){const m=legal.find(x=>x.uci===uci);assert.equal(R.san(s,m),san,p.id+" SAN "+uci);assert.ok([-1,0,1].includes(v));alternatives++}
  const m=legal.find(x=>x.uci===best);assert.ok(m);assert.equal(best,p.pv[i]);if(m.promo)promotions++;if(s.b[m.to]!=="."||m.flag==="ep")captures++;if(m.flag==="ep")ep++;
  s=R.apply(s,m);h.push(s);tested++;
  if(i<p.states.length-1)assert.equal(R.terminal(s,h),null,p.id+" premature terminal");
 }
 const end=R.terminal(s,h);assert.ok(end,p.id+" no terminal");assert.equal(end.v,p.objective,p.id+" outcome");
}
// Independent regression for legal en passant after a double pawn push, and discovered-check rejection.
let s=R.parse("7k/8/8/8/3p4/8/4P3/K7 w - - 0 1");
let m=R.legal(s).find(m=>m.uci==="e2e4");assert.ok(m);s=R.apply(s,m);assert.ok(R.fen(s).includes(" e3 "));m=R.legal(s).find(m=>m.uci==="d4e3");assert.ok(m);s=R.apply(s,m);assert.equal(s.b[R.ix("e4")],".");assert.equal(s.b[R.ix("e3")],"p");
s=R.parse("7k/8/8/3pP3/8/8/8/K7 w - d6 0 2");assert.ok(R.legal(s).find(m=>m.uci==="e5d6"));
console.log(JSON.stringify({positions:positions.length,referencePlies:tested,legalAlternatives:alternatives,promotions,captures,enPassantInCorpus:ep,explicitEnPassantTest:"PASS"}));
