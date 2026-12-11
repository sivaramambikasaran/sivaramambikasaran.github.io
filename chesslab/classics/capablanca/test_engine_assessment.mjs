import assert from "node:assert/strict";
import {PositionEngine,assess,validatePV} from "./engine-assessment.mjs";
const fen="7k/8/8/8/8/8/6Q1/6K1 w - - 0 1",base={depth:10,version:"Stockfish test",kind:"cp",value:100,uci:"g2g7"};
assert.equal(assess(base,{...base,uci:"g2g6",value:60}).accepted,true);
assert.equal(assess(base,{...base,uci:"g2g6",value:40}).accepted,false);
assert.equal(assess({...base,kind:"mate",value:3},{...base,uci:"g2g6",kind:"mate",value:7}).accepted,true);
assert.equal(assess({...base,kind:"mate",value:3},{...base,uci:"g2g6",value:1000}).accepted,false);
assert.throws(()=>assess(base,{...base,depth:11}),/Incomparable/);
assert.throws(()=>validatePV(fen,["a1a2"]));
let spawned=0,commands=[];
class Fake{constructor(){spawned++}postMessage(s){commands.push(s);const send=x=>queueMicrotask(()=>this.onmessage?.({data:x}));if(s==="uci")send("id name Stockfish test\nuciok");if(s==="isready")send("readyok");if(s.startsWith("go depth")){const u=s.includes("searchmoves")?"g2g6":"g2g7";send("info depth 10 multipv 1 score cp "+(u==="g2g7"?100:70)+" pv "+u+"\nbestmove "+u)}}terminate(){}}
const e=new PositionEngine({factory:()=>new Fake()});
assert.equal(spawned,0);
const a=await e.grade(fen,"g2g6",{depth:10});assert.equal(a.accepted,true);assert.equal(a.loss,30);assert.equal(spawned,1);assert(commands.includes("position fen "+fen));
console.log("CAPABLANCA_ENGINE_UNIT_PASS");
