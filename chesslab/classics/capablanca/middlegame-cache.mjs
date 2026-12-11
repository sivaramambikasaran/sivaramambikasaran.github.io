/* Release-specific precomputed facts; only exact FEN, depth and restriction hits.
 * No worker on a cache-only path. No guessing on misses. */
import {PositionEngine,assess,validatePV} from "./engine-assessment.mjs";
import {practicalReply} from "./middlegame-policy.mjs";
import {Chess} from "../../openings/vendor/chess.mjs";
export const PACK_VERSION="chapter3-cache-v1";
const key=(fen,depth,restrict="")=>JSON.stringify([fen,depth,restrict]);
const policyKey=(fen,depth)=>JSON.stringify([fen,depth]);
const engineName=x=>typeof x==="string"&&x.includes("Stockfish 19");
function validate(fen,depth,restrict,a){
 if(a.depth!==depth||!engineName(a.version)||!["cp","mate"].includes(a.kind)||!Number.isInteger(a.value)||!Array.isArray(a.pv)||a.pv[0]!==a.uci||(restrict&&restrict!==a.uci))throw Error("Invalid cached analysis");
 validatePV(fen,a.pv);
}
export class TrainingEngine{
 constructor({engine=new PositionEngine(),pack=null,record=false}={}){
  this.engine=engine;this.facts=new Map();this.policies=new Map();this.record=record;this.hits=0;this.misses=0;this.policyHits=0;this.policyMisses=0;
  if(pack)this.install(pack);
 }
 install(pack){
  if(pack.schema!==PACK_VERSION||!Array.isArray(pack.facts)||!Array.isArray(pack.policies)||pack.facts.length>12000||pack.policies.length>1500)throw Error("Unsupported engine pack");
  const facts=new Map(),policies=new Map();
  for(const [fen,depth,restrict,a] of pack.facts){
   if(!Number.isInteger(depth)||depth<6||depth>20||facts.has(key(fen,depth,restrict)))throw Error("Invalid cache key");
   // Published facts independently replayed in CI. Validate metadata on load;
   // replay the selected PV on first use, not all thousands on the main thread.
   if(a.depth!==depth||!engineName(a.version)||!["cp","mate"].includes(a.kind)||!Number.isInteger(a.value)||!Array.isArray(a.pv)||a.pv[0]!==a.uci||(restrict&&restrict!==a.uci))throw Error("Invalid cached analysis metadata");
   facts.set(key(fen,depth,restrict),a);
  }
  for(const [fen,depth,a] of pack.policies){
   if(!Number.isInteger(depth)||depth<6||depth>10||policies.has(policyKey(fen,depth))||!a.selected||!a.baseline||!Array.isArray(a.results))throw Error("Invalid policy cache");
   policies.set(policyKey(fen,depth),a);
  }
  this.facts=facts;this.policies=policies;
 }
 async search(fen,opts={}){
  const {depth=14,restrict="",signal}=opts;
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
  const k=key(fen,depth,restrict),a=this.facts.get(k);
  if(a){if(!a._validated){validate(fen,depth,restrict,a);Object.defineProperty(a,"_validated",{value:true})}this.hits++;return a}
  this.misses++;const result=await this.engine.search(fen,opts);
  if(this.record)this.facts.set(k,result);
  return result;
 }
 async grade(fen,move,opts={}){
  const best=await this.search(fen,opts),played=move===best.uci?best:await this.search(fen,{...opts,restrict:move});
  return {best,played,...assess(best,played,opts)};
 }
 async practical(fen,opts={}){
  const {depth=10,signal}=opts,k=policyKey(fen,depth);
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
  const a=this.policies.get(k);
  if(a){validate(fen,depth,"",a.baseline);validate(fen,depth,"",a.selected.engine);if(a.selected.uci!==a.selected.engine.uci||!a.results.some(r=>r.uci===a.selected.uci))throw Error("Invalid cached reply");this.policyHits++;return a}
  this.policyMisses++;const result=await practicalReply(this,fen,opts);if(this.record)this.policies.set(k,result);return result;
 }
 export(){return {schema:PACK_VERSION,facts:[...this.facts].map(([k,a])=>[...JSON.parse(k),a]),policies:[...this.policies].map(([k,a])=>[...JSON.parse(k),a])}}
 stats(){return {hits:this.hits,misses:this.misses,policyHits:this.policyHits,policyMisses:this.policyMisses}}
 dispose(){this.engine.dispose?.()}
}
let published=null;
export async function loadTrainingPack(){
 if(!published)published=fetch(new URL("chapter3-training-pack.json",import.meta.url)).then(r=>{if(!r.ok)throw Error("Pack unavailable");return r.json()}).catch(()=>null);
 return published;
}
