import {makeGame,play,identity,legal,validatePV,parseMasters,PILOT,MAX_REPERTOIRE_PLY} from "./model.mjs?v=horizon7";
const ROOT=identity(makeGame(PILOT)),DB="chesslab-opening-pack-v1",STORE="packs";
let installed=null,dbPromise;
export const OFFICIAL_RELEASES=Object.freeze({
 1000:Object.freeze({file:"three-knights-1000.json",manifest:"manifest.json",count:1000,depth:24,bytes:1071237,sha256:"fdfd2162170bb1937327dcfaff0dfede39cad3ca174113937f384f1b6d825855"}),
 10000:Object.freeze({file:"three-knights-10000.json",manifest:"manifest-10000.json",count:10000,depth:24,bytes:10882751,sha256:"56113aec1798e80914d5afbe2d616af982a798b2d41d9958f451fe27f53998a8"})
});

function database(){
 if(!globalThis.indexedDB)return Promise.resolve(null);
 if(!dbPromise)dbPromise=new Promise(resolve=>{
  let r;try{r=indexedDB.open(DB,1)}catch{resolve(null);return}
  r.onupgradeneeded=()=>r.result.createObjectStore(STORE);
  r.onsuccess=()=>resolve(r.result);r.onerror=r.onblocked=()=>resolve(null);
 });return dbPromise;
}
function validateHeader(raw){
 if(raw?.schema!==1||raw.opening!=="Three Knights"||raw.maxPly!==MAX_REPERTOIRE_PLY||JSON.stringify(raw.root)!==JSON.stringify(PILOT)||!Number.isInteger(raw.depth)||raw.depth<24||raw.depth>40||!Array.isArray(raw.entries)||raw.count!==raw.entries.length||raw.count<1||raw.count>10000||raw.source!=="Lichess Broadcast"||raw.license!=="CC BY-SA 4.0"||raw.ratingFilter!=="Both recorded Elo >= 2200"||!/^[a-f0-9]{64}$/.test(raw.engineSha256||"")||!Array.isArray(raw.months)||!raw.months.length||raw.months.some(x=>!/^https:\/\/database\.lichess\.org\/broadcast\/lichess_db_broadcast_\d{4}-\d{2}\.pgn\.zst$/.test(x.url)||!/^[a-f0-9]{64}$/.test(x.sha256)))throw Error("Unsupported or invalid knowledge pack");
}
export function validatePack(raw){
 validateHeader(raw);
 const index=new Map();
 for(const e of raw.entries){
  if(!Array.isArray(e.path)||e.path.length<5||e.path.length>=MAX_REPERTOIRE_PLY||identity(makeGame(e.path.slice(0,5)))!==ROOT)throw Error("Invalid pack path");
  const g=makeGame(e.path),moves=legal(g);
  if(g.isGameOver()||e.key!==identity(g)||index.has(e.key)||!Array.isArray(e.engine)||e.engine.length!==Math.min(3,moves.size))throw Error("Invalid pack node");
  const seen=new Set(),engine=e.engine.map((x,i)=>{
   if(x.rank!==i+1||!moves.has(x.uci)||seen.has(x.uci)||!Number.isInteger(x.depth)||x.depth<raw.depth||!["cp","mate"].includes(x.kind)||!Number.isSafeInteger(x.value)||typeof x.version!=="string"||!x.version.startsWith("Stockfish ")||!Array.isArray(x.pv)||x.pv[0]!==x.uci)throw Error("Invalid pack engine result");
   seen.add(x.uci);return {...x,whiteValue:g.turn()==="w"?x.value:-x.value,sanPV:validatePV(e.path,x.pv),pack:true};
  });
  if(!Array.isArray(e.broadcast))throw Error("Invalid broadcast data");
  const totals={white:0,draws:0,black:0};for(const m of e.broadcast)for(const k of Object.keys(totals))totals[k]+=m[k];
  const broadcast=e.broadcast.length?{...parseMasters({...totals,moves:e.broadcast},g),source:"Lichess Broadcast 2200+"}:null;
  index.set(e.key,{engine,broadcast});
 }
 return {index,count:raw.count,depth:raw.depth};
}

async function decodeOfficialPack(bytes,count){
 const release=OFFICIAL_RELEASES[count];
 if(!release||!(bytes instanceof ArrayBuffer)||bytes.byteLength!==release.bytes)throw Error("Official pack size mismatch");
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
 if(hash!==release.sha256)throw Error("Official pack checksum mismatch");
 const raw=JSON.parse(new TextDecoder().decode(bytes));validateHeader(raw);
 if(raw.count!==release.count||raw.depth!==release.depth)throw Error("Official pack metadata mismatch");
 // Exact released bytes were independently replayed in full. The browser
 // builds a cheap immutable-source index and validates queried move lists.
 const index=new Map();
 for(const e of raw.entries){
  if(typeof e.key!=="string"||index.has(e.key)||!Array.isArray(e.engine)||!Array.isArray(e.broadcast))throw Error("Official pack index mismatch");
  index.set(e.key,{raw:e})
 }
 return {index,count:raw.count,depth:raw.depth,official:true}
}
function officialRow(entry,g,depth){
 const e=entry.raw,moves=legal(g),seen=new Set();
 if(e.key!==identity(g)||e.engine.length!==Math.min(3,moves.size))throw Error("Official pack position mismatch");
 const engine=e.engine.map((r,i)=>{
  if(r.rank!==i+1||!moves.has(r.uci)||seen.has(r.uci)||r.depth<depth||!["cp","mate"].includes(r.kind)||!Number.isSafeInteger(r.value)||r.pv?.[0]!==r.uci)throw Error("Official pack move mismatch");
  seen.add(r.uci);return {...r,whiteValue:g.turn()==="w"?r.value:-r.value,pack:true}
 });
 const totals={white:0,draws:0,black:0};for(const m of e.broadcast)for(const k of Object.keys(totals))totals[k]+=m[k];
 const broadcast=e.broadcast.length?{...parseMasters({...totals,moves:e.broadcast},g),source:"Lichess Broadcast 2200+"}:null;
 return {engine,broadcast}
}
export async function installOfficialPack(bytes,count){
 const checked=await decodeOfficialPack(bytes,count);installed=checked;
 try{
  const db=await database();if(!db)return {...checked,persisted:false};
  const persisted=await new Promise(resolve=>{const tx=db.transaction(STORE,"readwrite");tx.oncomplete=()=>resolve(true);tx.onerror=tx.onabort=()=>resolve(false);tx.objectStore(STORE).put({official:true,count,bytes},"three-knights")});
  return {...checked,persisted};
 }catch{return {...checked,persisted:false}}
}

export function lookupPack(path,depth){
 if(!installed||path.length<5||path.length>=MAX_REPERTOIRE_PLY||depth>installed.depth)return null;
 const g=makeGame(path);if(g.isGameOver())return null;
 // Avoid reusing history-insensitive pack scores on a repeated position.
 const probe=makeGame(),keys=new Set([identity(probe)]);for(const u of path){play(probe,u);const k=identity(probe);if(keys.has(k))return null;keys.add(k)}
 const key=identity(g),entry=installed.index.get(key);if(!entry)return null;
 if(!entry.raw)return entry;
 try{const checked=officialRow(entry,g,installed.depth);installed.index.set(key,checked);return checked}catch{return null}
}
export async function installPack(raw){
 const checked=validatePack(raw);installed=checked;
 try{const db=await database();if(!db)return {...checked,persisted:false};
  const persisted=await new Promise(resolve=>{const tx=db.transaction(STORE,"readwrite");tx.oncomplete=()=>resolve(true);tx.onerror=tx.onabort=()=>resolve(false);tx.objectStore(STORE).put(raw,"three-knights")});
  return {...checked,persisted};
 }catch{return {...checked,persisted:false}}
}
export async function restorePack(){
 try{const db=await database();if(!db)return null;
  const raw=await new Promise(resolve=>{const r=db.transaction(STORE).objectStore(STORE).get("three-knights");r.onsuccess=()=>resolve(r.result);r.onerror=()=>resolve(null)});
  if(raw)installed=raw.official?await decodeOfficialPack(raw.bytes,raw.count):validatePack(raw);return installed;
 }catch{return null}
}
