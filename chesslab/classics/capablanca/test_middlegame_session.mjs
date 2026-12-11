import assert from "node:assert/strict";
import {Chess} from "../../openings/vendor/chess.mjs";
import {MiddlegameSession} from "./middlegame-session.mjs";
import {uci} from "./engine-assessment.mjs";
const fen=new Chess().fen();
class Stub{
 calls=0;fail=false;
 async grade(root,move,{depth}){this.calls++;assert(new Chess(root).moves({verbose:true}).map(uci).includes(move));return {accepted:move!=="a2a3",loss:move==="a2a3"?90:0,best:{depth},played:{depth}}}
 async search(root){if(this.fail)throw Error("unavailable");const g=new Chess(root);return {uci:uci(g.moves({verbose:true})[0])}}
}
const e=new Stub(),s=new MiddlegameSession({fen,engine:e,decisions:2,mode:"exam"});
assert.equal(e.calls,0);await assert.rejects(s.submit("e2e5"));assert.equal(e.calls,0);
e.fail=true;await assert.rejects(s.submit("e2e4"),/unavailable/);assert.equal(s.snapshot().fen,fen);assert.equal(s.snapshot().completed,0);
e.fail=false;let r=await s.submit("e2e4");assert.equal(r.completed,1);assert.equal(r.moves.length,2);assert.deepEqual(r.records,[]);assert.equal(r.accepted,null);assert.throws(()=>s.review(0));
r=await s.submit(r.legal[0]);assert.equal(r.ended,"horizon");assert.equal(r.completed,2);assert.equal(r.records.length,2);assert.equal(r.moves.length,4);assert.equal(s.review(0).uci,"e2e4");await assert.rejects(s.submit("a2a3"));
const a=new MiddlegameSession({fen,engine:new Stub(),mode:"practice",decisions:1});r=await a.submit("a2a3");assert.equal(r.accepted,0);assert.equal(r.records[0].grade.loss,90);
const mating=new MiddlegameSession({fen:"7k/5Q2/6K1/8/8/8/8/8 w - - 0 1",engine:new Stub()});r=await mating.submit("f7g7");assert.equal(r.ended,"win");assert.equal(r.moves.length,1);assert.equal(r.records[0].reply,null);
let release;const slow={grade:()=>new Promise(resolve=>{release=resolve}),search:()=>{throw Error("must not search")}};
const c=new MiddlegameSession({fen,engine:slow});const pending=c.submit("e2e4");assert(c.snapshot().busy);await assert.rejects(c.submit("d2d4"));c.cancel();release({accepted:true});await assert.rejects(pending,/Cancelled/);assert.equal(c.snapshot().fen,fen);assert.equal(c.snapshot().completed,0);assert.equal(c.snapshot().busy,false);
console.log("MIDDLEGAME_SESSION_UNIT_PASS");
