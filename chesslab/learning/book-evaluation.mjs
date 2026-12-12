/* Compare against the prescribed move, not the globally preferred move.
 * Both restricted searches use the same root, engine and requested depth.
 * A mate/nonmate ambiguity is not proof that a move loses a forced mate. */
import {PositionEngine} from "../classics/capablanca/engine-assessment.mjs?v=resources1";
import {engineResources} from "./engine-resources.mjs?v=1";
export function compareBook(book,played,{tolerance=50}={}){
 if(!Number.isInteger(tolerance)||tolerance<0||!["cp","mate"].includes(book?.kind)||!["cp","mate"].includes(played?.kind)||!Number.isInteger(book.value)||!Number.isInteger(played.value)||book.depth!==played.depth||book.version!==played.version)throw Error("Incomparable evaluations");
 if(book.kind==="cp"&&played.kind==="cp")return book.value-played.value<=tolerance?"good":"bad";
 if(book.kind==="mate"&&played.kind==="mate")return Math.sign(played.value)>=Math.sign(book.value)?"good":"bad";
 if(played.kind==="mate")return played.value>0?"good":"bad";
 if(book.value<0)return "good";
 return "unknown";
}
const abortError=()=>new DOMException("Cancelled","AbortError");
export class BookEvaluator{
 // Explicitly injected engines retain the existing one-engine test/API path.
 constructor(engine=null,{resources=engineResources(),factory=opts=>new PositionEngine({...opts,persistent:true}),adaptive=engine===null}={}){
  this.resources=engine?{workers:1,hashMb:null,totalHashMb:null}:resources;
  if(![1,2].includes(this.resources.workers)||(!engine&&![16,32].includes(this.resources.hashMb)))throw Error("Invalid resource budget");
  this.adaptive=adaptive;this.generation=0;this.lastDepth=null;this.factory=factory;this.engine=engine||factory({hashMb:this.resources.hashMb});this.secondary=null;this.active=null;
 }
 async compare(fen,expected,played,{signal,depth=14}={}){
  if(signal?.aborted)throw abortError();if(expected===played)return "book";
  const at=this.generation;let rows=await this.compareAtDepth(fen,expected,played,{signal,depth});
  if(at!==this.generation||signal?.aborted)throw abortError();
  let verdict=compareBook(...rows),actual=depth;
  // Never lower the original depth. Escalate both lanes only for ambiguity
  // or near-threshold CP loss. Do not publish a shallow verdict on failure.
  if(this.adaptive&&depth===14&&(verdict==="unknown"||rows.every(x=>x.kind==="cp")&&Math.abs(rows[0].value-rows[1].value-50)<=15)){
   rows=await this.compareAtDepth(fen,expected,played,{signal,depth:18});
   if(at!==this.generation||signal?.aborted)throw abortError();verdict=compareBook(...rows);actual=18;
  }
  this.lastDepth=actual;return verdict;
 }
 async compareAtDepth(fen,expected,played,{signal,depth=14}={}){
  if(signal?.aborted)throw abortError();
  if(expected===played)throw Error("Distinct moves required");
  // One comparison at a time. Abort both searches on skip/restart/navigation.
  if(this.active)throw Error("Another book comparison is active");
  const ctrl=new AbortController(),abort=()=>ctrl.abort(),opts={depth,signal:ctrl.signal};
  this.active=ctrl;signal?.addEventListener("abort",abort,{once:true});
  const sequential=async()=>{const a=await this.engine.search(fen,{...opts,restrict:expected}),b=await this.engine.search(fen,{...opts,restrict:played});return [a,b]};
  try{
   let rows;
   if(this.resources.workers===2){
    let jobs=[],failed=null;
    try{
     this.secondary??=this.factory({hashMb:this.resources.hashMb});
     const secondary=this.secondary;
     // Promise.allSettled drains both workers before reuse or fallback.
     jobs=[Promise.resolve().then(()=>this.engine.search(fen,{...opts,restrict:expected})),Promise.resolve().then(()=>secondary.search(fen,{...opts,restrict:played}))];
     // A failure in either lane cancels the other; no half-result is graded.
     const stopOnFailure=p=>p.catch(e=>{failed??=e;ctrl.abort();throw e});
     rows=await Promise.all(jobs.map(stopOnFailure));
    }catch(e){
     ctrl.abort();await Promise.allSettled(jobs);
     if(this.active!==ctrl)throw abortError();
     this.secondary?.dispose();this.secondary=null;
     if(signal?.aborted||(failed||e)?.name==="AbortError")throw abortError();
     // Resource/load failure: same depth, same engine and hash. Never lower depth.
     const retry=new AbortController();this.active=retry;signal?.removeEventListener("abort",abort);
     const cancelRetry=()=>retry.abort();signal?.addEventListener("abort",cancelRetry,{once:true});
     this.resources={...this.resources,workers:1,totalHashMb:this.resources.hashMb};
     try{if(signal?.aborted)throw abortError();const a=await this.engine.search(fen,{depth,signal:retry.signal,restrict:expected});const b=await this.engine.search(fen,{depth,signal:retry.signal,restrict:played});if(retry.signal.aborted)throw abortError();return [a,b]}
     finally{signal?.removeEventListener("abort",cancelRetry);if(this.active===retry)this.active=null}
    }
   }else rows=await sequential();
   if(ctrl.signal.aborted)throw abortError();
   return rows;
  }finally{signal?.removeEventListener("abort",abort);if(this.active===ctrl)this.active=null}
 }
 dispose(){this.generation++;this.active?.abort();this.active=null;this.engine.dispose();this.secondary?.dispose();this.secondary=null}
}
