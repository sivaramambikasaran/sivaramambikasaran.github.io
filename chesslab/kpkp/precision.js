/* Independent JS counterpart of precision.py; options are exact WDL values. */
(function(root){
"use strict";
const LIMIT=64,DEPTH=2;
const demand=(total,good)=>total<=1?0:Math.floor(100*(total-good)/total)+(good===1?100:0);
class BudgetExceeded extends Error{}
async function evaluate(R,s,h,candidates,options,limit=LIMIT){
 let remaining=limit;
 async function visit(state,path,depth){
  if(depth===0||R.terminal(state,path)||!state.b.some(p=>p==="P"||p==="p")||path.slice(0,-1).some(x=>R.positionKey(x)===R.positionKey(state)))return 0;
  if(remaining<=0)throw new BudgetExceeded();remaining--;
  const rows=await options(state,path);if(!rows?.length)throw Error("Missing precision options");
  const best=Math.max(...rows.map(a=>a.v)),good=rows.filter(a=>a.v===best).sort((a,b)=>a.uci<b.uci?-1:a.uci>b.uci?1:0);
  const white=state.t==="w",immediate=white?demand(rows.length,good.length):0;
  if(white&&depth===1)return immediate;
  const values=[];
  for(const a of good){const next=R.apply(state,a.m);values.push(await visit(next,[...path,next],depth-Number(white)))}
  return white?immediate+Math.min(...values):Math.max(...values)
 }
 const out=new Map();
 try{for(const a of candidates.slice().sort((a,b)=>a.uci<b.uci?-1:a.uci>b.uci?1:0)){const next=R.apply(s,a.m);out.set(a.uci,await visit(next,[...h,next],DEPTH))}}
 catch(e){if(e instanceof BudgetExceeded)return null;throw e}
 return out
}
root.Precision={LIMIT,DEPTH,demand,evaluate};
})(typeof module!=="undefined"?module.exports:globalThis);
