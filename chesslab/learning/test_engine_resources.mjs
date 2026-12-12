import assert from "node:assert/strict";
import {engineResources} from "./engine-resources.mjs";
import {BookEvaluator,compareBook} from "./book-evaluation.mjs";
import {PositionEngine} from "../classics/capablanca/engine-assessment.mjs";
assert.deepEqual(engineResources({cores:8,memory:8,coarse:false}),{workers:2,hashMb:32,totalHashMb:64});
assert.equal(engineResources({cores:2,memory:8,coarse:false}).workers,1);
assert.equal(engineResources({cores:8,memory:2,coarse:false}).workers,1);
assert.equal(engineResources({cores:8,memory:8,coarse:true}).workers,1);
assert.equal(engineResources({cores:8,memory:null,coarse:false}).hashMb,16);
const root="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const pair={workers:2,hashMb:16,totalHashMb:32},one={workers:1,hashMb:16,totalHashMb:16};
let calls=[],active=0,peak=0,created=0,disposed=0;
function fake({fail=false,borderline=false}={}){
 return ()=>{const lane=++created;return {search(fen,{depth,restrict,signal}){calls.push({lane,fen,depth,restrict});active++;peak=Math.max(active,peak);return new Promise((resolve,reject)=>{let done=false;const finish=(err,row)=>{if(done)return;done=true;clearTimeout(t);signal?.removeEventListener("abort",abort);active--;err?reject(err):resolve(row)};const abort=()=>finish(new DOMException("Cancelled","AbortError"));const t=setTimeout(()=>{if(fail&&lane===2)finish(Error("Worker unavailable"));else finish(null,{version:"Stockfish 19 test",depth,kind:"cp",value:restrict==="e2e4"?(borderline&&depth===14?55:80):0})},8);signal?.addEventListener("abort",abort,{once:true});if(signal?.aborted)abort()})},dispose(){disposed++}}}
}
const reset=()=>{calls=[];active=peak=created=disposed=0};
let e=new BookEvaluator(null,{resources:pair,factory:fake(),adaptive:false});
assert.equal(await e.compare(root,"e2e4","d2d4"),"bad");assert.equal(peak,2);assert.deepEqual(calls.map(c=>c.depth),[14,14]);e.dispose();
reset();e=new BookEvaluator(null,{resources:one,factory:fake(),adaptive:false});assert.equal(await e.compare(root,"e2e4","d2d4"),"bad");assert.equal(peak,1);assert.equal(created,1);e.dispose();
reset();e=new BookEvaluator(null,{resources:pair,factory:fake({fail:true}),adaptive:false});assert.equal(await e.compare(root,"e2e4","d2d4"),"bad");assert.equal(e.resources.workers,1);assert.equal(active,0);assert(calls.every(c=>c.depth===14));e.dispose();
reset();e=new BookEvaluator(null,{resources:pair,factory:fake({borderline:true}),adaptive:true});assert.equal(await e.compare(root,"e2e4","d2d4"),"bad");assert.deepEqual(calls.map(c=>c.depth),[14,14,18,18]);assert.equal(e.lastDepth,18);e.dispose();
reset();e=new BookEvaluator(null,{resources:pair,factory:fake(),adaptive:false});const ctrl=new AbortController();const pending=e.compare(root,"e2e4","d2d4",{signal:ctrl.signal});await Promise.resolve();ctrl.abort();await assert.rejects(pending,{name:"AbortError"});assert.equal(active,0);assert.equal(calls.length,2);e.dispose();
reset();e=new BookEvaluator(null,{resources:pair,factory:fake(),adaptive:false});const old=e.compare(root,"e2e4","d2d4");await Promise.resolve();e.dispose();await assert.rejects(old,{name:"AbortError"});assert.equal(active,0);assert.equal(await e.compare(root,"e2e4","d2d4"),"bad");e.dispose();
assert.throws(()=>compareBook({kind:"cp",value:0,depth:14,version:"Stockfish 19"},{kind:"cp",value:0,depth:18,version:"Stockfish 19"}));
assert.throws(()=>new PositionEngine({hashMb:1024}));
console.log("ENGINE_RESOURCE_POLICY_PARALLEL_FALLBACK_ADAPTIVE_CANCEL_PASS");
