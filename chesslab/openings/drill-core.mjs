import {MAX_REPERTOIRE_PLY,makeGame,identity,legal,marked,uci} from "./model.mjs";
export const DRILL_STORAGE="chesslab-opening-drill-v1";
export function readDrillHistory(raw){
 try{const d=JSON.parse(raw);return Array.isArray(d)?d.filter(x=>x&&["white","black"].includes(x.color)&&["practice","exam"].includes(x.mode)&&Array.isArray(x.replies)&&x.replies.every(r=>typeof r==="string")&&typeof x.outcome==="string").slice(-200):[]}catch{return []}
}
export class DrillSession{
 constructor(graph,study,color,root,mode,history=[],line=null){
  if(!["white","black"].includes(color)||!["practice","exam"].includes(mode))throw Error("Invalid drill settings");
  this.line=line?[...line]:null;if(this.line){makeGame(this.line);if(!root.every((u,i)=>u===this.line[i]))throw Error("Line root mismatch")}this.graph=graph;this.study=study;this.color=color;this.mode=mode;this.path=root.slice();this.game=makeGame(root);this.history=history;this.errors=0;this.assisted=false;this.replies=[];this.decisions=0;this.outcome=null;this.firstDeviation=null
 }
 get owner(){return this.game.turn()===(this.color==="white"?"w":"b")}
 get expected(){if(this.line){const u=this.line[this.path.length],m=legal(this.game).get(u);return m?[{uci:u,san:m.san}]:[]}return (this.graph[this.color][identity(this.game)]||[]).filter(e=>legal(this.game).has(e.uci))}
 check(){
  if(this.outcome)return this.outcome;
  if(this.game.isGameOver())return this.outcome="terminal";
  if(this.line&&this.path.length===this.line.length)return this.outcome="variation complete";
  if(!this.line&&marked(this.study,this.color,this.path))return this.outcome="marked endpoint";
  if(!this.expected.length)return this.outcome="coverage gap";
  return null
 }
 push(u){this.game.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]});this.path.push(u)}
 learner(u){
  if(this.check()||!this.owner||!legal(this.game).has(u))throw Error("Not a legal learner move");
  const expected=this.expected;
  if(!expected.some(e=>e.uci===u)){
   this.errors++;if(!this.firstDeviation)this.firstDeviation={fen:this.game.fen(),path:this.path.slice(),played:legal(this.game).get(u).san,expected:expected.map(e=>e.san)};
   if(this.mode==="exam"){this.push(u);this.outcome="repertoire deviation"}
   return false
  }
  this.decisions++;this.push(u);this.check();return true
 }
 hint(){if(this.mode!=="practice"||this.check()||!this.owner)throw Error("Hint unavailable");this.assisted=true;return this.expected.map(e=>e.san)}
 opponent(){
  if(this.check()||this.owner)throw Error("Not an opponent turn");
  const prefix=identity(this.game)+"|",counts=new Map();
  for(const a of this.history)if(a.color===this.color&&a.mode===this.mode)for(const r of a.replies)counts.set(r,(counts.get(r)||0)+1);
  for(const r of this.replies)counts.set(r,(counts.get(r)||0)+1);
  const known=this.study[this.color].known[identity(this.game)]||[];
  const rank=u=>{const r=known.find(r=>r.uci===u);return r?Math.min(r.engineRank||99,r.mastersRank||99):99};
  const options=this.expected.sort((a,b)=>(counts.get(prefix+a.uci)||0)-(counts.get(prefix+b.uci)||0)||rank(a.uci)-rank(b.uci)||a.uci.localeCompare(b.uci));
  const choice=options[0];this.replies.push(prefix+choice.uci);this.push(choice.uci);this.check();return choice.san
 }
 report(){
  if(!this.outcome)throw Error("Drill has not ended");
  return {color:this.color,mode:this.mode,outcome:this.outcome,decisions:this.decisions,errors:this.errors,assisted:this.assisted,firstDeviation:this.firstDeviation,replies:[...this.replies],path:[...this.path],success:["terminal","variation complete","marked endpoint"].includes(this.outcome)&&this.decisions>0&&!this.errors&&!this.assisted}
 }
}
