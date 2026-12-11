/* Exact move facts are relative to the successor's side to move.
 * Local tables and complete audited packs first; one remote request at a time
 * for uncached positions. Never substitute a historical move or engine score. */
import {Chess} from "../../openings/vendor/chess.mjs";
export const key=g=>g.fen().split(" ").slice(0,4).join(" ");
export const uci=m=>m.from+m.to+(m.promotion||"");
export const opposite=c=>c==="w"?"b":"w";
export function terminal(g){
 if(g.isCheckmate())return {v:g.turn()==="b"?1:-1,reason:"Checkmate."};
 if(g.isStalemate())return {v:0,reason:"Stalemate."};
 if(g.isInsufficientMaterial())return {v:0,reason:"Insufficient material."};
 if(g.isDrawByFiftyMoves())return {v:0,reason:"Fifty-move draw (automatically claimed)."};
 if(g.isThreefoldRepetition())return {v:0,reason:"Threefold repetition (automatically claimed)."};
 return null
}
const categories={win:2,loss:-2,draw:0,"cursed-win":1,"blessed-loss":-1};
const reflect=s=>s[0]+(9-Number(s[1]));
export function canonical(g){
 let w,b,p,kind,owner;const non=g.board().flat().filter(x=>x&&x.type!=="k");
 if(non.length!==1)return null;const piece=non[0];owner=piece.color;
 if(!["p","q","r"].includes(piece.type))return null;
 const ix=s=>{if(owner==="b")s=reflect(s);return s.charCodeAt(0)-97+8*(Number(s[1])-1)};
 for(const x of g.board().flat().filter(Boolean)){if(x.type==="k"){if(x.color===owner)w=ix(x.square);else b=ix(x.square)}else p=ix(x.square)}
 kind=piece.type.toUpperCase();return {s:{w,b,p,kind,t:g.turn()===owner?0:1},owner,actual:u=>owner==="w"?u:reflect(u.slice(0,2))+reflect(u.slice(2,4))+u.slice(4)}
}
export function verifyRows(g,rows){
 const legal=new Map(g.moves({verbose:true}).map(m=>[uci(m),m]));
 if(!Array.isArray(rows)||rows.length!==legal.size)throw Error("Incomplete exact move list");
 const seen=new Set();
 return rows.map(row=>{
  if(!Array.isArray(row)||row.length!==4)throw Error("Malformed move fact");
  const [u,san,w,d]=row,m=legal.get(u);
  if(!m||seen.has(u)||m.san!==san||![-2,-1,0,1,2].includes(w)||!Number.isInteger(d)||Math.abs(d)>10000)throw Error("Invalid exact move fact: "+u);
  seen.add(u);return {u,m,w,d}
 })
}
export function rawRemote(g,data){
 if(!Array.isArray(data?.moves))throw Error("Invalid tablebase response");
 return verifyRows(g,data.moves.map(m=>[m.uci,m.san,m.checkmate?-2:categories[m.category],m.checkmate?-1:m.dtz??(m.category==="draw"?0:null)]))
}
export function localRows(g,C,T){
 const c=canonical(g);if(!c)return null;
 const list=g.moves({verbose:true}),by=new Map(C.legal(c.s).map(m=>[c.actual(m.uci),m]));
 if(list.length!==by.size||list.some(m=>!by.has(uci(m))))throw Error("Local solver move-list mismatch");
 // The existing three-piece table is distance to mate (or promotion), not DTZ.
 // Its distance provides a conservative bound for the remaining quiet phase.
 return list.map(m=>{const a=by.get(uci(m)),n=a.s,score=C.score(n,T);let w=0,d=0;
  if(score>1){w=c.s.t===0?-2:2;d=Math.max(1,score-2)}
  return {u:uci(m),m,w,d,conservative:true}
 })
}
function outcome(g,a,clockFacts){
 const known=clockFacts?.get(key(g)+" "+g.fen().split(" ")[4])?.[a.u];
 g.move(a.m);
 try{
  const end=terminal(g);if(end)return end.v;
  let v=Math.abs(a.w)===2?Math.sign(a.w)*(g.turn()==="w"?1:-1):0;
  if(Number.isInteger(known))v=known;
  else if(v&&g.fen().split(" ")[4]!=="0"){
   const total=Number(g.fen().split(" ")[4])+Math.abs(a.d);
   // At the rounded-DTZ boundary we cannot certify a result from a raw row.
   if(total===100)throw Error("Clock boundary needs a history-specific exact lookup; attempt paused.");
   if(total>100){if(a.conservative)throw Error("Local distance bound insufficient for clock-specific result.");v=0}
  }
  // Immediate claim available to the side that is losing overrides raw WDL.
  if(v&&g.turn()!==(v===1?"w":"b")&&Number(g.fen().split(" ")[4])>=7){
   for(const m of g.moves({verbose:true})){g.move(m);const e=terminal(g);g.undo();if(e?.v===0&&/repetition|Fifty/.test(e.reason)){v=0;break}}
  }
  return v
 }finally{g.undo()}
}
export class Oracle{
 constructor(C,T,{fetcher=fetch,base="https://tablebase.lichess.ovh/standard",limit=2048}={}){this.C=C;this.T=T;this.fetcher=fetcher;this.base=base;this.limit=limit;this.cache=new Map();this.local=new Map();this.seeds=new Map();this.references=new Map();this.clockFacts=new Map();this.preferNativePack=false;this.lastRequest=-Infinity}
 install(pack){
  if(pack?.version!==1||typeof pack.rows!=="object"||Array.isArray(pack.rows)||Object.keys(pack.rows).length>20000)throw Error("Invalid local pack");
  const verified=new Map();
  for(const [k,rows] of Object.entries(pack.rows)){const g=new Chess(k+" 0 1");if(key(g)!==k||g.board().flat().filter(Boolean).length>7)throw Error("Bad pack position");verifyRows(g,rows);verified.set(k,rows)}
  this.local=verified
 }
 installSeeds(pack){if(pack?.version!==1||!pack.rows||Object.keys(pack.rows).length>16)throw Error("Invalid service seed pack");const verified=new Map();for(const [k,rows] of Object.entries(pack.rows)){const g=new Chess(k+" 0 1");if(key(g)!==k)throw Error("Invalid service seed");verifyRows(g,rows);verified.set(k,rows)}this.seeds=verified}
 installReferences(pack){
  if(pack?.version!==1||pack.baseSha256!=="2eb33fd02d86ec77ff4ffdf6c4eb6599109e7470e9f472ce51dde3d8c1f8829a"||!this.local.size)throw Error("Reference pack identity mismatch");
  const native=new Map(this.local),service=new Map(this.seeds);
  for(const [object,target] of [[pack.native,native],[pack.service,service]]){
   if(!object||Array.isArray(object)||Object.keys(object).length>1000)throw Error("Invalid reference facts");
   for(const [k,rows] of Object.entries(object)){const g=new Chess(k+" 0 1");if(key(g)!==k||g.board().flat().filter(Boolean).length>7)throw Error("Invalid reference position");verifyRows(g,rows);target.set(k,rows)}
  }
  const refs=new Map(Object.entries(pack.reply||{}));
  for(const [k,u] of refs){const a=native.get(k)||service.get(k);if(!a?.some(x=>x[0]===u))throw Error("Invalid reference reply")}
  this.local=native;this.seeds=service;this.references=refs
 }
 async raw(g,signal,{localOnly=false}={}){
  const own=this.preferNativePack&&this.local.has(key(g))?null:localRows(g,this.C,this.T);if(own)return {rows:own,source:"Local three-piece solver"};
  const k=key(g),stored=this.local.get(k)||this.seeds.get(k)||this.cache.get(k);
  if(stored)return {rows:verifyRows(g,stored),source:this.local.has(k)?"Verified local pack":this.seeds.has(k)?"Cached exact service facts":"Session exact cache"};
  if(localOnly)throw Error("Local exact fact missing");
  if(g.board().flat().filter(Boolean).length>7)throw Error("Outside seven-piece scope");
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
  const delay=Math.max(0,1000-(performance.now()-this.lastRequest));
  if(delay)await new Promise((resolve,reject)=>{const timer=setTimeout(resolve,delay);signal?.addEventListener("abort",()=>{clearTimeout(timer);reject(new DOMException("Cancelled","AbortError"))},{once:true})});
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");this.lastRequest=performance.now();
  const ctrl=new AbortController(),abort=()=>ctrl.abort(),timer=setTimeout(abort,12000);signal?.addEventListener("abort",abort,{once:true});
  try{
   const res=await this.fetcher(this.base+"?fen="+encodeURIComponent(k+" 0 1"),{signal:ctrl.signal});
   if(!res.ok)throw Error("Tablebase HTTP "+res.status);
   const rows=rawRemote(g,await res.json());if(ctrl.signal.aborted)throw new DOMException("Cancelled","AbortError");
   this.cache.set(k,rows.map(a=>[a.u,a.m.san,a.w,a.d]));if(this.cache.size>this.limit)this.cache.delete(this.cache.keys().next().value);
   return {rows,source:"Live exact tablebase (cached for this session)"}
  }finally{clearTimeout(timer);signal?.removeEventListener("abort",abort)}
 }
 async options(g,signal,opts){
  const raw=await this.raw(g,signal,opts);
  return {source:raw.source,rows:raw.rows.map(a=>({...a,v:outcome(g,a,this.clockFacts)}))}
 }
 // Preserve actual best result first. In three-piece endings retain Policy 7
 // where admissible; elsewhere use mate/zeroing progress, resistance and local
 // precision pressure. No extra remote probes solely for tie-breaking.
 async reply(g,rows,signal){
  const factor=g.turn()==="w"?1:-1,best=Math.max(...rows.map(a=>factor*a.v)),good=rows.filter(a=>factor*a.v===best);
  const preferredNative=good.find(a=>a.u===this.references.get(key(g)));
  if(this.preferNativePack&&best<0&&preferredNative&&Math.abs(preferredNative.d)===Math.max(...good.map(a=>Math.abs(a.d))))return preferredNative;
  const c=canonical(g);if(c){const counts=new Map();const hist=new Chess(g.history({verbose:true})[0]?.before||g.fen());for(const m of g.history({verbose:true})){const z=canonical(hist);if(z){const k=z.s.kind+":"+this.C.encode(z.s);counts.set(k,(counts.get(k)||0)+1)}hist.move(m)}const z=canonical(hist);if(z){const k=z.s.kind+":"+this.C.encode(z.s);counts.set(k,(counts.get(k)||0)+1)}const preferred=this.C.challenge7(c.s,this.T,counts);const a=preferred&&good.find(x=>x.u===c.actual(preferred.uci));if(a)return a}
  // Precomputed native/service reference is a modern DTZ/pressure choice,
  // not a historical script. Use only within today's best-outcome and
  // maximum-resistance distance tier. Novel positions use the dynamic policy.
  const reference=good.find(a=>a.u===this.references.get(key(g)));
  if(best<0&&reference&&Math.abs(reference.d)===Math.max(...good.map(a=>Math.abs(a.d))))return reference;
  const ranked=[];let slice=performance.now();
  for(const a of good){
   if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
   if(performance.now()-slice>=5){await new Promise(r=>setTimeout(r,0));slice=performance.now()}
   g.move(a.m);try{
    const end=terminal(g),zero=Number(g.fen().split(" ")[4])===0;let pressure=0;
    if(!end){try{const next=await this.options(g,signal,{localOnly:true});const sign=g.turn()==="w"?1:-1,top=Math.max(...next.rows.map(x=>sign*x.v));pressure=1-next.rows.filter(x=>sign*x.v===top).length/next.rows.length}catch{}}
    ranked.push({a,rank:[best>0?(end?.v===factor?0:1):0,best>0?(zero?0:1):0,best>0?Math.abs(a.d):best<0?-Math.abs(a.d):0,end&&best===0?1:0,-pressure]})
   }finally{g.undo()}
  }
  ranked.sort((a,b)=>{for(let i=0;i<a.rank.length;i++)if(a.rank[i]!==b.rank[i])return a.rank[i]-b.rank[i];return a.a.u.localeCompare(b.a.u)});
  return ranked[0]?.a
 }
}
