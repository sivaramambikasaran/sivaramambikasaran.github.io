import fs from "node:fs";import assert from "node:assert/strict";
import {makeGame,identity,legal,validatePV,parseMasters,PILOT} from "../openings/model.mjs";
const pack=JSON.parse(fs.readFileSync("pack-build/three-knights.json","utf8")),keys=new Set();
assert.equal(pack.maxPly,30);assert.equal(pack.count,pack.entries.length);assert(pack.depth>=24);
assert.deepEqual(pack.root,PILOT);
for(const e of pack.entries){
 const g=makeGame(e.path);assert(e.path.length>=5&&e.path.length<30);assert.equal(identity(g),e.key);assert(!keys.has(e.key));keys.add(e.key);
 assert(e.path.slice(0,5).length===5&&identity(makeGame(e.path.slice(0,5)))===identity(makeGame(PILOT)));
 const moves=legal(g),seen=new Set();assert.equal(e.engine.length,Math.min(3,moves.size));
 for(const [i,r] of e.engine.entries()){assert.equal(r.rank,i+1);assert(r.depth>=pack.depth&&moves.has(r.uci)&&!seen.has(r.uci));seen.add(r.uci);assert(["cp","mate"].includes(r.kind)&&Number.isInteger(r.value)&&r.pv[0]===r.uci);validatePV(e.path,r.pv)}
 const totals={white:0,draws:0,black:0};for(const m of e.broadcast)for(const k of Object.keys(totals))totals[k]+=m[k];
 parseMasters({...totals,moves:e.broadcast},g);
}
console.log("INDEPENDENT_PACK_PASS",keys.size,"depth",pack.depth);
