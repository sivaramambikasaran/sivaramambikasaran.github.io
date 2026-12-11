import {makeGame,identity,legal,parseMasters} from "./model.mjs?v=multi14";
export const DATABASES=[
 {id:"masters",name:"Lichess Masters",short:"Masters"},
 {id:"classic",name:"Classic Chess · master database / private index",short:"Classic Chess"},
 {id:"lumbra",name:"Lumbra's Gigabase · local import",short:"Lumbra"},
 {id:"broadcast",name:"Lichess Broadcast · 2200+",short:"Broadcast 2200+"},
 {id:"pgnmentor",name:"PGN Mentor · local import",short:"PGN Mentor"},
 {id:"elite",name:"Lichess Elite · local import",short:"Lichess Elite"},
 {id:"online",name:"Lichess online · 2500+ rating group (blitz/rapid/classical)",short:"Online 2500+"}
];
export const LOCAL_IDS=["lumbra","pgnmentor","elite","classic"],DEFAULT_IDS=["masters","lumbra","broadcast","pgnmentor","elite"];
export const MODES=["masters","safeguard","hybrid","engine"];
export const PREF_KEY="chesslab-opening-provider-settings-v1";
export function settings(raw){
 try{const x=JSON.parse(raw);if(MODES.includes(x.mode)&&Array.isArray(x.ids)&&x.ids.every(id=>DATABASES.some(d=>d.id===id)))return {mode:x.mode,ids:[...new Set(x.ids)],verify:x.verify!==false}}catch{}
 return {mode:"masters",ids:[...DEFAULT_IDS],verify:true}
}
export function union(g,engine,dbs,evals=[]){
 const moves=legal(g),by=new Map(),scores=new Map([...evals,...engine].map(e=>[e.uci,e]));
 const ensure=u=>{if(!moves.has(u))throw Error("Illegal recommendation "+u);if(!by.has(u))by.set(u,{uci:u,san:moves.get(u).san,sourceRanks:{},evaluation:scores.get(u)});return by.get(u)};
 engine.slice(0,3).forEach((e,i)=>{ensure(e.uci).engineRank=i+1});
 for(const [id,db] of dbs)db.top.slice(0,3).forEach((m,i)=>{const row=ensure(m.uci);row.sourceRanks[id]=i+1;row.mastersRank=Math.min(row.mastersRank||99,i+1)});
 return [...by.values()]
}
let classicCache=new Map(),lastClassic=0,classicQueue=Promise.resolve(),classicBlocked=0;
export async function classic(path,{signal}={}){
 const g=makeGame(path),key=identity(g);if(classicCache.has(key))return classicCache.get(key);
 const prev=classicQueue;let release;classicQueue=new Promise(r=>release=r);
 try{
  await prev;if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
  if(classicCache.has(key))return classicCache.get(key);
  if(Date.now()<classicBlocked)throw Error("Rate limited");
  const delay=Math.max(0,lastClassic+1100-Date.now());if(delay)await new Promise(r=>setTimeout(r,delay));
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");lastClassic=Date.now();
  const url=new URL("https://classicchess.com/api/v1/opening-explorer/");
  url.searchParams.set("fen",g.fen());url.searchParams.set("source_key","masterdb");url.searchParams.set("moves","50");url.searchParams.set("topGames","0");
  const response=await fetch(url,{signal,credentials:"omit",cache:"no-store"});
  if(response.status===429){classicBlocked=Date.now()+60000;throw Error("Rate limited")}
  if(!response.ok)throw Error("HTTP "+response.status);
  const result=parseMasters(await response.json(),g);
  classicCache.set(key,result);if(classicCache.size>256)classicCache.delete(classicCache.keys().next().value);return result;
 }finally{release()}
}
const local=new Map();let dbPromise;
function openDB(){
 if(!globalThis.indexedDB)return Promise.resolve(null);
 if(!dbPromise)dbPromise=new Promise(resolve=>{let r;try{r=indexedDB.open("chesslab-local-opening-databases-v1",1)}catch{resolve(null);return}r.onupgradeneeded=()=>r.result.createObjectStore("indexes");r.onsuccess=()=>resolve(r.result);r.onerror=r.onblocked=()=>resolve(null)});
 return dbPromise
}
export function validateIndex(raw){
 if(raw?.schema!==1||!LOCAL_IDS.includes(raw.source)||raw.maxPly!==30||!Array.isArray(raw.entries)||raw.entries.length>100000||!raw.entries.length||typeof raw.attribution!=="string"||!raw.attribution||!Number.isSafeInteger(raw.games)||raw.games<1)throw Error("Invalid local database index");
 const rows=new Map();
 for(const e of raw.entries){
  if(!Array.isArray(e.path)||e.path.length>=30)throw Error("Invalid index path");
  const g=makeGame(e.path),key=identity(g);if(e.key!==key||rows.has(key)||g.isGameOver()||!Array.isArray(e.moves)||!e.moves.length)throw Error("Invalid index position");
  const totals={white:0,draws:0,black:0};for(const m of e.moves)for(const k of Object.keys(totals))totals[k]+=m[k];
  const db=parseMasters({...totals,moves:e.moves},g);
  if(db.rows.reduce((n,m)=>n+m.games,0)!==db.total||db.total>raw.games)throw Error("Invalid index game counts");
  rows.set(key,db);
 }
 return {id:raw.source,count:rows.size,games:raw.games,attribution:raw.attribution,rows}
}
export function localIndex(id,g){
 const data=local.get(id);if(!data)return null;
 const key=identity(g),entry=data.rows.get(key);
 if(!entry)return {total:0,top:[],rows:[]};
 if(!data.official||entry.top)return entry;
 // The released bytes were fully independently replayed; validate the actual
 // queried position once more, not 25k game histories on every startup.
 const totals={white:0,draws:0,black:0};
 for(const m of entry.moves)for(const k of Object.keys(totals))totals[k]+=m[k];
 const db=parseMasters({...totals,moves:entry.moves},g);
 if(db.total>data.games||db.rows.reduce((n,m)=>n+m.games,0)!==db.total)throw Error("Invalid Elite counts");
 data.rows.set(key,db);return db
}
export function localInfo(id){return local.get(id)}
export async function installIndex(raw){
 const info=validateIndex(raw);local.set(info.id,info);
 try{const db=await openDB();if(!db)return {...info,persisted:false};
  const persisted=await new Promise(resolve=>{const t=db.transaction("indexes","readwrite");t.oncomplete=()=>resolve(true);t.onerror=t.onabort=()=>resolve(false);t.objectStore("indexes").put(raw,info.id)});return {...info,persisted};
 }catch{return {...info,persisted:false}}
}
const ELITE_SHA="e725cd312024904a2c6527fd927a755cb07b1c19023d0faa21e1a66448f84fa6";
async function officialElite(bytes){
 if(!(bytes instanceof ArrayBuffer)||bytes.byteLength>25_000_000)throw Error("Invalid Elite release bytes");
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
 if(hash!==ELITE_SHA)throw Error("Elite index checksum mismatch");
 const raw=JSON.parse(new TextDecoder().decode(bytes));
 if(raw.source!=="elite"||raw.schema!==1||raw.maxPly!==30||raw.games!==1805||raw.entries.length!==25111)throw Error("Elite manifest mismatch");
 const rows=new Map(raw.entries.map(e=>[e.key,{moves:e.moves}]));
 if(rows.size!==25111)throw Error("Elite position count mismatch");
 const data={id:"elite",count:rows.size,games:raw.games,attribution:raw.attribution,rows,official:true};
 local.set("elite",data);return data
}
export async function installOfficialElite(bytes){
 const info=await officialElite(bytes);
 try{const db=await openDB();if(!db)return {...info,persisted:false};
  const persisted=await new Promise(resolve=>{const t=db.transaction("indexes","readwrite");t.oncomplete=()=>resolve(true);t.onerror=t.onabort=()=>resolve(false);t.objectStore("indexes").put({official:true,bytes},"elite")});return {...info,persisted}
 }catch{return {...info,persisted:false}}
}
export async function restoreIndexes(){
 try{const db=await openDB();if(!db)return;const raws=await new Promise(resolve=>{const r=db.transaction("indexes").objectStore("indexes").getAll();r.onsuccess=()=>resolve(r.result);r.onerror=()=>resolve([])});for(const raw of raws)try{if(raw.official)await officialElite(raw.bytes);else{const info=validateIndex(raw);local.set(info.id,info)}}catch{} }catch{}
}
