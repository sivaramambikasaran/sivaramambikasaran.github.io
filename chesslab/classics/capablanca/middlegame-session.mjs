/* Experimental bounded middlegame training. No historical move is required.
 * A completed decision is atomic: engine failure never counts against the learner.
 * Chess.js retains the played history; engine scores currently use FEN only.
 * Finite-depth evaluation is not a proof of the game's theoretical result. */
import {Chess} from "../../openings/vendor/chess.mjs";
import {uci} from "./engine-assessment.mjs";
import {TrainingEngine} from "./middlegame-cache.mjs";
import {checkpoint,precision} from "./middlegame-goals.mjs";
import {practicalReply} from "./middlegame-policy.mjs";
function move(g,u){
 if(typeof u!=="string"||!/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(u))throw Error("Invalid UCI move");
 return g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]});
}
function terminal(g,side){
 if(g.isCheckmate())return g.turn()===side?"loss":"win";
 if(g.isDraw())return "draw";
 return null;
}
export class MiddlegameSession {
 #engine; #root; #game; #moves=[]; #records=[]; #side; #depth; #limit; #mode; #busy=false; #ended=null; #generation=0; #controller=null; #goal; #checkpoint=null; #opposition;
 constructor({fen,engine=new TrainingEngine(),depth=14,decisions=4,mode="practice",goal=null,opposition="strongest"}){
  if(!Number.isInteger(decisions)||decisions<1||decisions>12||!Number.isInteger(depth)||depth<6||depth>20||!["practice","exam"].includes(mode)||!["strongest","practical"].includes(opposition))throw Error("Invalid session configuration");
  const g=new Chess(fen);
  if(g.isGameOver())throw Error("Starting position is terminal");
  this.#root=g.fen();this.#game=g;this.#side=g.turn();this.#engine=engine;this.#depth=depth;this.#limit=decisions;this.#mode=mode;this.#goal=goal;this.#opposition=opposition;
 }
 #clone(){const g=new Chess(this.#root);for(const u of this.#moves)move(g,u);return g}
 snapshot({detail=true}={}){
  const reveal=this.#mode==="practice"||!!this.#ended;
  return {fen:this.#game.fen(),root:this.#root,side:this.#side,mode:this.#mode,opposition:this.#opposition,depth:this.#depth,limit:this.#limit,completed:this.#records.length,busy:this.#busy,ended:this.#ended,legal:!detail||this.#busy||this.#ended?[]:this.#game.moves({verbose:true}).map(uci),moves:[...this.#moves],records:reveal&&detail?structuredClone(this.#records):[],accepted:reveal?this.#records.filter(r=>r.grade.accepted).length:null,precision:reveal?precision(this.#records):null,checkpoint:reveal?this.#checkpoint:null};
 }
 cancel(){this.#generation++;this.#controller?.abort();this.#controller=null;this.#busy=false}
 async submit(u){
  if(this.#busy||this.#ended)throw Error("Session not accepting moves");
  const g=this.#clone(),root=g.fen(),chosen=move(g,u);
  const gen=++this.#generation,controller=new AbortController(),signal=controller.signal;this.#controller=controller;this.#busy=true;
  const check=()=>{if(signal.aborted||gen!==this.#generation)throw new DOMException("Cancelled","AbortError")};
  try{
   const opts={depth:this.#depth,signal};
   const grade=await this.#engine.grade(root,u,opts);check();
   const endAfterLearner=terminal(g,this.#side);
   let reply=null,replySAN=null,resistance=null;
   if(!endAfterLearner){
    const a=this.#opposition==="practical"?(resistance=await (this.#engine.practical?this.#engine.practical(g.fen(),{...opts,depth:Math.min(10,this.#depth),fallbackDepth:this.#depth}):practicalReply(this.#engine,g.fen(),{...opts,depth:Math.min(10,this.#depth)}))).selected:await this.#engine.search(g.fen(),opts);check();
    reply=a.uci;replySAN=move(g,reply).san;
   }
   const result=terminal(g,this.#side);
   const record={root,uci:u,san:chosen.san,grade,reply,replySAN,resistance,after:g.fen()};
   const prospective=[...this.#records,record];let achieved=null;
   if(this.#goal){let positionScore=null;if(!result&&(prospective.length===this.#limit||(prospective.length>=2&&prospective.every(r=>r.grade.accepted)&&(this.#goal.type||this.#goal)!=="mate")))positionScore=await this.#engine.search(g.fen(),opts);check();achieved=checkpoint({goal:this.#goal,root:this.#root,fen:g.fen(),side:this.#side,records:prospective,positionScore,terminal:result});}
   check();this.#moves.push(u);if(reply)this.#moves.push(reply);
   this.#game=g;this.#records.push(record);this.#checkpoint=achieved;
   if(result)this.#ended=result;else if(achieved?.achieved)this.#ended="educational";else if(this.#records.length===this.#limit)this.#ended="horizon";
  }finally{if(gen===this.#generation){this.#busy=false;this.#controller=null}}
  return this.snapshot();
 }
 review(index){
  if(!this.#ended)throw Error("Review is available after completion");
  if(!Number.isInteger(index)||index<0||index>=this.#records.length)throw Error("Invalid review index");
  return structuredClone(this.#records[index]);
 }
 dispose(){this.cancel();this.#engine.dispose?.()}
}
