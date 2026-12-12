/* Explicit optional analysis profiles, never used for automatic grading.
 * Only audited same-origin, pinned assets may be installed. Threaded WASM
 * requires isolation; independent single-worker search is the safe fallback.
 * Do not mix evaluations from different networks or worker configurations. */
import {PositionEngine} from "../classics/capablanca/engine-assessment.mjs?v=variants1";
const profiles=Object.freeze({
 "lite-single":{id:"stockfish-19-lite-single-19.0.1",file:"stockfish-19-lite-single.js",threads:1,hashMb:16},
 "lite-threaded":{id:"stockfish-19-lite-threaded-19.0.1",file:"stockfish-19-lite.js",threads:2,hashMb:32},
 "full-single":{id:"stockfish-19-full-single-19.0.1",file:"stockfish-19-single.js",threads:1,hashMb:32}
});
export function variantPlan(requested,{isolated=globalThis.crossOriginIsolated===true,shared=typeof globalThis.SharedArrayBuffer==="function",cores=globalThis.navigator?.hardwareConcurrency??1}={}){
 if(!Object.hasOwn(profiles,requested))throw Error("Unknown engine profile");
 const fallback=requested==="lite-threaded"&&(!isolated||!shared||cores<4);
 const effective=fallback?"lite-single":requested;
 return {...profiles[effective],requested,effective,reason:fallback?"Threaded WASM requires cross-origin isolation, shared memory and sufficient CPU; using Lite single-threaded.":""};
}
export function createOptionalEngine(requested,{capabilities,workerFactory=uri=>new Worker(uri),timeout=120000}={}){
 const plan=variantPlan(requested,capabilities);
 // Optional binaries are installed only by the pinned-asset release process.
 // No third-party CDN worker or unreviewed site-wide service worker.
 const directory=plan.effective==="lite-single"?"../openings/vendor/":"../engine-assets/19.0.1/";
 const uri=new URL(directory+plan.file,import.meta.url);
 const engine=new PositionEngine({factory:()=>workerFactory(uri),engineId:plan.id,threads:plan.threads,hashMb:plan.hashMb,timeout,persistent:false,memoryCache:false});
 return {plan,engine};
}
