// Cache locally computed engine results only. No third-party database redistribution.
const DB="chesslab-opening-analysis-v1",STORE="engine",LIMIT=2000,MAX_AGE=30*86400000;
let dbPromise;
function database(){
 if(!globalThis.indexedDB)return Promise.resolve(null);
 if(!dbPromise)dbPromise=new Promise(resolve=>{
  let req;try{req=indexedDB.open(DB,1)}catch{resolve(null);return}
  req.onupgradeneeded=()=>{const s=req.result.createObjectStore(STORE,{keyPath:"key"});s.createIndex("time","time")};
  req.onsuccess=()=>resolve(req.result);req.onerror=()=>resolve(null);req.onblocked=()=>resolve(null);
 });
 return dbPromise;
}
export async function readEngine(key){
 try{const db=await database();if(!db)return null;return await new Promise(resolve=>{
  const req=db.transaction(STORE).objectStore(STORE).get(key);
  req.onsuccess=()=>{const x=req.result;resolve(x&&Date.now()-x.time<MAX_AGE?x.rows:null)};req.onerror=()=>resolve(null);
 })}catch{return null}
}
export async function writeEngine(key,rows){
 try{const db=await database();if(!db)return false;return await new Promise(resolve=>{
  const tx=db.transaction(STORE,"readwrite"),s=tx.objectStore(STORE);
  tx.oncomplete=()=>resolve(true);tx.onerror=tx.onabort=()=>resolve(false);
  s.put({key,rows,time:Date.now()});
  const count=s.count();count.onsuccess=()=>{let excess=count.result-LIMIT;if(excess<=0)return;const c=s.index("time").openCursor();c.onsuccess=()=>{const v=c.result;if(v&&excess>0){v.delete();excess--;v.continue()}}};
 })}catch{return false}
}
