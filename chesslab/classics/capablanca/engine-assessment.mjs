/* FEN-based bounded engine analysis for historical positions.
 * No chess-quality claim from recall; every legal candidate is eligible.
 * Worker starts only upon explicit analysis. Scores use root side perspective. */
import {Chess} from "../../openings/vendor/chess.mjs";
import {parseInfo} from "../../openings/model.mjs?v=responsive28";
import {readEngine,writeEngine} from "../../openings/analysis-cache.mjs?v=realtime6";
const ENGINE_ID="stockfish-19-lite-single-19.0.1";
const workerURL=new URL("../../openings/vendor/stockfish-19-lite-single.js",import.meta.url);
const cache=new Map(),LIMIT=128;
export const uci=m=>m.from+m.to+(m.promotion||"");
export function validatePV(fen,pv){const g=new Chess(fen);if(!Array.isArray(pv)||!pv.length||pv.length>256)throw Error("Invalid PV");return pv.map(u=>{if(!/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(u))throw Error("Invalid UCI");return g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]}).san})}
export function assess(best,played,{tolerance=50}={}){
 if(!["cp","mate"].includes(best.kind)||!["cp","mate"].includes(played.kind)||!Number.isInteger(best.value)||!Number.isInteger(played.value)||best.depth!==played.depth||best.version!==played.version)throw Error("Incomparable engine evaluations");
 if(best.uci===played.uci)return {accepted:true,loss:0,reason:"Engine's preferred move"};
 if(best.kind==="mate"&&best.value>0)return {accepted:played.kind==="mate"&&played.value>0,loss:null,reason:played.kind==="mate"&&played.value>0?"Preserves a found forced mate":"Does not preserve the found mate"};
 if(played.kind==="mate"&&played.value<0)return {accepted:best.kind==="mate"&&best.value<0,loss:null,reason:best.kind==="mate"&&best.value<0?"Both searches find a forced loss; survival length is not scored":"Allows a found forced mate"};
 if(played.kind==="mate"&&played.value>0)return {accepted:true,loss:null,reason:"Finds a forced mate"};
 if(best.kind==="mate")return {accepted:true,loss:null,reason:"Restricted search did not confirm the baseline forced loss"};
 const loss=Math.max(0,best.value-played.value);
 return {accepted:loss<=tolerance,loss,reason:loss<=tolerance?"Within "+tolerance+" centipawns of the preferred evaluation":"Evaluation falls by "+loss+" centipawns"}
}
export class PositionEngine{
 constructor({factory=()=>new Worker(workerURL),timeout=60000,hashMb=null,persistent=false,memoryCache=true,engineId=ENGINE_ID,threads=1}={}){if(hashMb!==null&&![16,32].includes(hashMb))throw Error("Unsupported hash budget");if(![ENGINE_ID,"stockfish-19-lite-threaded-19.0.1","stockfish-19-full-single-19.0.1"].includes(engineId)||![1,2].includes(threads)||engineId!=="stockfish-19-lite-threaded-19.0.1"&&threads!==1||persistent&&engineId!==ENGINE_ID)throw Error("Unsupported engine configuration");this.engineId=engineId;this.threads=threads;this.factory=factory;this.timeout=timeout;this.hashMb=hashMb;this.persistent=persistent;this.memoryCache=memoryCache;this.worker=null;this.cancel=null}
 dispose(){this.cancel?.();this.worker?.terminate();this.worker=null}
 async search(fen,{depth=14,restrict="",signal}={}){
  const g=new Chess(fen),legal=new Set(g.moves({verbose:true}).map(uci));
  if(!Number.isInteger(depth)||depth<6||depth>20||!legal.size||restrict&&!legal.has(restrict))return Promise.reject(Error("Invalid position analysis request"));
  if(signal?.aborted)return Promise.reject(new DOMException("Cancelled","AbortError"));
  const key=JSON.stringify(["position-v2",this.engineId,fen,depth,restrict,this.hashMb,...(this.threads===1?[]:[this.threads])]);
  if(this.memoryCache&&cache.has(key))return cache.get(key);
  if(this.persistent){
   const stored=await Promise.race([readEngine(key),new Promise(resolve=>setTimeout(()=>resolve(null),75))]);
   if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
   if(stored?.length===1){try{const x=stored[0];if(x.depth!==depth||x.rank!==1||!legal.has(x.uci)||restrict&&x.uci!==restrict||!["cp","mate"].includes(x.kind)||!Number.isInteger(x.value)||typeof x.version!=="string"||!/^Stockfish 19(?:\\b|$)/.test(x.version)||!Array.isArray(x.pv)||x.pv[0]!==x.uci)throw Error("Invalid cached analysis");return {...x,sanPV:validatePV(fen,x.pv)}}catch{/* invalid entry: search again */}}
  }
  if(this.cancel)return Promise.reject(Error("Another engine search is active"));
  return new Promise((resolve,reject)=>{
   let w;try{w=this.worker||this.factory();this.worker=w}catch(e){reject(e);return}
   let done=false,phase="uci",version="",row=null;
   const end=(error,result)=>{if(done)return;done=true;clearTimeout(timer);signal?.removeEventListener("abort",abort);this.cancel=null;w.onmessage=null;w.onerror=null;if(error){w.terminate();this.worker=null;reject(error)}else{if(this.memoryCache){cache.set(key,result);if(cache.size>LIMIT)cache.delete(cache.keys().next().value)}if(this.persistent&&/^Stockfish 19(?:\\b|$)/.test(result.version))void writeEngine(key,[result]);resolve(result)}};
   const abort=()=>end(new DOMException("Cancelled","AbortError"));this.cancel=abort;
   const timer=setTimeout(()=>end(Error("Engine search timed out")),this.timeout);signal?.addEventListener("abort",abort,{once:true});
   w.onerror=e=>end(Error(e.message||"Engine failed"));
   w.onmessage=event=>{try{for(const line of String(event.data).split(/\r?\n/)){
    if(done)break;if(line.startsWith("id name "))version=line.slice(8);
    if(phase==="uci"&&line==="uciok"){phase="ready";w.postMessage("setoption name MultiPV value 1");if(this.hashMb!==null)w.postMessage("setoption name Hash value "+this.hashMb);if(this.threads>1)w.postMessage("setoption name Threads value "+this.threads);w.postMessage("ucinewgame");w.postMessage("isready");continue}
    if(phase==="ready"&&line==="readyok"){phase="search";w.postMessage("position fen "+fen);w.postMessage("go depth "+depth+(restrict?" searchmoves "+restrict:""));continue}
    if(phase!=="search")continue;
    const p=parseInfo(line);if(p&&p.rank===1&&p.depth===depth)row=p;
    if(line.startsWith("bestmove ")){const u=line.split(" ")[1];if(!row||row.uci!==u||!legal.has(u)||restrict&&u!==restrict||!version.includes("Stockfish"))throw Error("Incomplete or invalid engine result");end(null,{...row,version,sanPV:validatePV(fen,row.pv)})}
   }}catch(e){end(e)}};
   w.postMessage("uci")
  })
 }
 async grade(fen,move,opts={}){const best=await this.search(fen,opts);const played=move===best.uci?best:await this.search(fen,{...opts,restrict:move});return {best,played,...assess(best,played,opts)}}
}
