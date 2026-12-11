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
  this.engine=engine;this.facts=new Map();this.policies=new Map();this.recent=new Map();this.recentPolicies=new Map();this.record=record;this.hot=new Set();this.hits=0;this.misses=0;this.policyHits=0;this.policyMisses=0;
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
  const k=key(fen,depth,restrict);if(this.record&&!opts.policyInternal)this.hot.add(k);const a=this.facts.get(k)||this.recent.get(k);
  if(a){if(!a._validated){validate(fen,depth,restrict,a);Object.defineProperty(a,"_validated",{value:true})}this.hits++;return a}
  this.misses++;const result=await this.engine.search(fen,opts);
  Object.defineProperty(result,"_validated",{value:true,configurable:true});if(this.record)this.facts.set(k,result);else{this.recent.set(k,result);if(this.recent.size>512)this.recent.delete(this.recent.keys().next().value)}
  return result;
 }
 async grade(fen,move,opts={}){
  const best=await this.search(fen,opts),played=move===best.uci?best:await this.search(fen,{...opts,restrict:move});
  return {best,played,...assess(best,played,opts)};
 }
 async practical(fen,opts={}){
  const {depth=10,signal,fallbackDepth=depth}=opts,k=policyKey(fen,depth),recentKey=JSON.stringify([fen,depth,fallbackDepth]);
  if(signal?.aborted)throw new DOMException("Cancelled","AbortError");
  const a=this.policies.get(k)||this.recentPolicies.get(recentKey);
  if(a){if(!a._validated){validate(fen,a.fallback?fallbackDepth:depth,"",a.baseline);validate(fen,a.fallback?fallbackDepth:depth,"",a.selected.engine);const x=a.baseline,y=a.selected.engine;if(a.selected.uci!==y.uci||!a.results.some(r=>r.uci===a.selected.uci)||x.kind!==y.kind||(x.kind==="cp"?y.value<x.value-25:Math.sign(x.value)!==Math.sign(y.value)||Math.abs(x.value-y.value)>2))throw Error("Invalid cached reply");Object.defineProperty(a,"_validated",{value:true})}this.policyHits++;return a}
  this.policyMisses++;let result;if(this.record){result=await practicalReply(this,fen,opts)}else{const base=await this.search(fen,{depth:fallbackDepth,signal});const row={uci:base.uci,engine:base,stages:[],pressure:0};result={selected:row,baseline:base,results:[row],fallback:true}}Object.defineProperty(result,"_validated",{value:true});if(this.record)this.policies.set(k,result);else{this.recentPolicies.set(recentKey,result);if(this.recentPolicies.size>128)this.recentPolicies.delete(this.recentPolicies.keys().next().value)}return result;
 }
 export({full=false}={}){return {schema:PACK_VERSION,facts:[...this.facts].filter(([k])=>full||this.hot.has(k)).map(([k,a])=>[...JSON.parse(k),a]),policies:[...this.policies].map(([k,a])=>[...JSON.parse(k),a])}}
 stats(){return {hits:this.hits,misses:this.misses,policyHits:this.policyHits,policyMisses:this.policyMisses}}
 dispose(){this.engine.dispose?.()}
}
let published=null;
export async function loadTrainingPack(){
 if(!published)published=fetch(new URL("chapter3-training-pack.json",import.meta.url)).then(r=>{if(!r.ok)throw Error("Pack unavailable");return r.json()}).catch(()=>null);
 return published;
}
