/* Examination results are separate from spaced repetition and timed cycles. */
(function(root){
"use strict";
const label=v=>({1:"Win",0:"Draw","-1":"Loss"})[v];
function decision(ply,san,options,uci){
 if(!options.length||options.some(a=>![-1,0,1].includes(a.v)))throw Error("Unverified examination alternatives");
 const best=Math.max(...options.map(a=>a.v)),chosen=options.find(a=>a.uci===uci);
 if(!chosen)throw Error("Illegal examination move");
 return {ply,san,before:best,after:chosen.v,alternatives:options.filter(a=>a.v===best).map(a=>a.san)}
}
function summarize(goal,result,moves,elapsed){
 const errors=moves.filter(m=>m.after<m.before),success=result>=goal;
 return {goal,result,success,perfect:success&&!errors.length,elapsed:Math.max(0,elapsed),moves:moves.length,errors:errors.length,first:errors[0]||null,decisions:moves.slice()}
}
function render(el,report){
 el.replaceChildren();if(!report)return;
 const add=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;el.append(n);return n};
 add("h3","Examination report");
 add("p","Target: "+label(report.goal)+" · Final result: "+label(report.result)+" · "+(report.success?"Objective achieved":"Objective not achieved"));
 add("p",report.moves+" White moves · "+report.errors+" outcome-changing errors · "+Math.floor(report.elapsed/1000)+" seconds");
 if(report.first)add("p","First error: "+Math.ceil(report.first.ply/2)+". "+report.first.san+" ("+label(report.first.before)+" → "+label(report.first.after)+").");
 else add("p","No outcome-changing White moves.");
 for(const m of report.decisions){
  if(m.before===m.after)continue;
  add("p",Math.ceil(m.ply/2)+". "+m.san+": "+label(m.before)+" → "+label(m.after)+". Better: "+m.alternatives.join(", ")+".")
 }
 add("p","Use Review my line to examine the verified tablebase alternatives at each position. Results are separate from practice progress.")
}
root.Examination={decision,summarize,render,label};
})(typeof module!=="undefined"?module.exports:globalThis);
