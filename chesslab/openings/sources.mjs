import {makeGame,legal,validatePV,parseInfo,parseMasters} from "./model.mjs?v=multi14";
import {readEngine,writeEngine} from "./analysis-cache.mjs?v=realtime6";
const workerUrl=new URL("./vendor/stockfish-19-lite-single.js",import.meta.url);
// Keep one completed worker warm; cancel a busy worker by terminating it.
// Cache exact requested depth + full move history + ordered searchmoves, never mix clocks or ranks.
let idleWorker=null;
const engineCache=new Map(),CACHE_LIMIT=256;
function putCache(key,rows){engineCache.delete(key);engineCache.set(key,rows);if(engineCache.size>CACHE_LIMIT)engineCache.delete(engineCache.keys().next().value)}
async function search(path,{depth=12,restrict=[],signal,timeout=90000}={}){
 return new Promise((resolve,reject)=>{
  const g=makeGame(path),moves=legal(g);
  if(!Number.isInteger(depth)||depth<1||depth>30||restrict.some(u=>!moves.has(u))||new Set(restrict).size!==restrict.length){reject(Error("Invalid analysis settings"));return}
  const n=Math.min(restrict.length||3,moves.size);
  if(!n){resolve([]);return}
  if(signal?.aborted){reject(new DOMException("Cancelled","AbortError"));return}
  const key=JSON.stringify(["stockfish-19-lite-single-19.0.1",path,depth,restrict]);
  if(engineCache.has(key)){const value=engineCache.get(key);putCache(key,value);resolve(value);return}
  let w;try{w=idleWorker||new Worker(workerUrl);idleWorker=null}catch(e){reject(e);return}
  let done=false,phase="uci",version="",byDepth=new Map();
  const end=(error,value)=>{if(done)return;done=true;clearTimeout(timer);signal?.removeEventListener("abort",abort);w.onmessage=null;w.onerror=null;if(error){w.terminate();reject(error)}else{idleWorker?.terminate();idleWorker=w;putCache(key,value);void writeEngine(key,value);resolve(value)}};
  const abort=()=>end(new DOMException("Cancelled","AbortError"));
  const timer=setTimeout(()=>end(Error("Engine timed out; choose a lower depth")),timeout);
  signal?.addEventListener("abort",abort,{once:true});
  w.onerror=e=>end(Error(e.message||"Engine failed to load"));
  w.onmessage=ev=>{try{
   for(const line of String(ev.data).split(/\r?\n/)){
    if(done)break;
    if(line.startsWith("id name "))version=line.slice(8);
    if(phase==="uci"&&line==="uciok"){phase="ready";w.postMessage("setoption name MultiPV value "+n);w.postMessage("isready");continue}
    if(phase==="ready"&&line==="readyok"){phase="search";w.postMessage("position startpos"+(path.length?" moves "+path.join(" "):""));w.postMessage("go depth "+depth+(restrict.length?" searchmoves "+restrict.join(" "):""));continue}
    if(phase!=="search")continue;
    const info=parseInfo(line);
    if(info&&info.rank<=n){if(!byDepth.has(info.depth))byDepth.set(info.depth,new Map());byDepth.get(info.depth).set(info.rank,info)}
    if(line.startsWith("bestmove ")){
     const full=[...byDepth.entries()].filter(([d,x])=>d>=depth&&x.size===n).sort((a,b)=>b[0]-a[0])[0];
     if(!full)throw Error("Engine returned incomplete MultiPV at requested depth");
     const rows=[...full[1].values()].sort((a,b)=>a.rank-b.rank);
     if(new Set(rows.map(x=>x.uci)).size!==n||rows.some(x=>!moves.has(x.uci)||(restrict.length&&!restrict.includes(x.uci))))throw Error("Invalid engine result");
     if(!version)throw Error("Missing engine identity");
     end(null,rows.map(x=>({...x,version,whiteValue:g.turn()==="w"?x.value:-x.value,sanPV:validatePV(path,x.pv)})));
    }
   }
  }catch(e){end(e)}};
  w.postMessage("uci");
 });
}
export async function analyze(path,opts={}){
 const {depth=12,restrict=[],signal}=opts,g=makeGame(path),moves=legal(g);
 if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
 if(!Number.isInteger(depth)||depth<1||depth>30||restrict.some(u=>!moves.has(u))||new Set(restrict).size!==restrict.length)throw Error("Invalid analysis settings");
 const key=JSON.stringify(["stockfish-19-lite-single-19.0.1",path,depth,restrict]),n=Math.min(restrict.length||3,moves.size);
 if(engineCache.has(key)){const v=engineCache.get(key);putCache(key,v);return v}
 // A blocked browser storage backend must not block interactive play.
 const cached=await Promise.race([readEngine(key),new Promise(resolve=>setTimeout(()=>resolve(null),75))]);
 if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
 if(Array.isArray(cached)&&cached.length===n&&n>0){
  try{
   const seen=new Set();
   const rows=cached.map((x,i)=>{
    if(x.rank!==i+1||!moves.has(x.uci)||seen.has(x.uci)||x.depth!==depth||!["cp","mate"].includes(x.kind)||!Number.isInteger(x.value)||typeof x.version!=="string"||!x.version.includes("Stockfish")||!Array.isArray(x.pv)||x.pv[0]!==x.uci||(restrict.length&&!restrict.includes(x.uci)))throw Error("Invalid cached analysis");
    seen.add(x.uci);return {...x,whiteValue:g.turn()==="w"?x.value:-x.value,sanPV:validatePV(path,x.pv)}
   });putCache(key,rows);return rows;
  }catch{/* ignore corrupt cache and recompute */}
 }
 return search(path,opts)
}

let lastRequest=0,blockedUntil=0,requestQueue=Promise.resolve();
const cache=new Map();
export async function masters(path,{signal,token="",kind="masters"}={}){
 if(!["masters","online"].includes(kind))throw Error("Invalid Lichess source");
 const g=makeGame(path),key=kind+"|"+g.fen().split(" ").slice(0,4).join(" ");
 if(cache.has(key))return cache.get(key);
 // Serialize requests, including a cancelled request's cleanup, without rejecting the next position.
 const previous=requestQueue;let release;
 requestQueue=new Promise(resolve=>{release=resolve});
 try{
  await previous;
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
  if(cache.has(key))return cache.get(key);
  if(Date.now()<blockedUntil)throw Error("Masters rate limited; retry after one minute");
  const delay=Math.max(0,lastRequest+1100-Date.now());
  if(delay)await new Promise(r=>setTimeout(r,delay));
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
  lastRequest=Date.now();
  const url=new URL("https://explorer.lichess.ovh/"+(kind==="online"?"lichess":"masters"));
  if(kind==="online"){url.searchParams.set("ratings","2500");url.searchParams.set("speeds","blitz,rapid,classical");url.searchParams.set("recentGames","0")}
  url.searchParams.set("fen",g.fen());url.searchParams.set("moves","256");url.searchParams.set("topGames","0");
  const local=new AbortController(),abort=()=>local.abort(),timer=setTimeout(abort,20000);
  signal?.addEventListener("abort",abort,{once:true});
  try{
   const response=await fetch(url,{signal:local.signal,headers:token?{Authorization:"Bearer "+token}:{},credentials:"omit",cache:"no-store"});
   if(response.status===429){blockedUntil=Date.now()+60000;throw Error("Masters rate limited; retry after one minute")}
   if(response.status===401||response.status===403)throw Error("Masters access requires authorization or is restricted");
   if(!response.ok)throw Error("Masters HTTP "+response.status);
   const result=parseMasters(await response.json(),g);cache.set(key,result);return result;
  }finally{clearTimeout(timer);signal?.removeEventListener("abort",abort)}
 }finally{release()}
}
