/* Bounded tactical minimax, Black perspective. Root WDL is a separate mandatory filter.
Full legal moves for 3 plies after the candidate (2 for three-piece positions);
then up to 2 quiescence plies: captures, promotions, all check evasions.
*/
(function(root){
"use strict";
const W={p:100,n:320,b:330,r:500,q:900},MATE=100000,MAX_NODES=12000;
function evaluate(s){let sum=0;for(let p of s.b){let w=W[p.toLowerCase()]||0;sum+=(p===p.toLowerCase()?1:-1)*w}return sum}
function insufficient(s){let pieces=s.b.map((p,i)=>[p.toLowerCase(),i]).filter(x=>![".","k"].includes(x[0]));return !pieces.length||pieces.length===1&&["b","n"].includes(pieces[0][0])||pieces.every(x=>x[0]==="b")&&new Set(pieces.map(x=>(x[1]%8+(x[1]>>3))%2)).size===1}
function search(R,after,depth=3,qdepth=2,limit=MAX_NODES){
 const cache=new Map();let nodes=0;
 function rec(s,d,q,alpha,beta){
  if(++nodes>limit)throw Error("tactical node budget");
  const k=s.b.join("")+"|"+s.t+"|"+s.ep+"|"+s.half+"|"+d+"|"+q;
  if(cache.has(k))return cache.get(k);
  let ms=R.legal(s),checked=R.checked(s);
  if(!ms.length)return checked?(s.t==="w"?MATE:-MATE):0;
  if(insufficient(s)||s.half>=100)return 0;
  const maximize=s.t==="b",stand=evaluate(s);
  if(d<=0&&q<=0)return stand;
  let best=maximize?-Infinity:Infinity;
  if(d<=0&&!checked){
   // Stand pat is a horizon heuristic, not a legal pass; never use in check.
   best=stand;if(maximize)alpha=Math.max(alpha,best);else beta=Math.min(beta,best);
   if(alpha>=beta)return best;
   ms=ms.filter(m=>s.b[m.to]!=="."||m.flag==="ep"||m.promo);
  }
  if(!ms.length)return best;
  const priority=m=>(W[s.b[m.to].toLowerCase()]||0)+(m.promo?W[m.promo]:0)+(m.flag==="ep"?100:0);
  ms.sort((a,b)=>priority(b)-priority(a)||(a.uci<b.uci?-1:1));
  const oa=alpha,ob=beta;let cut=false;
  for(let m of ms){
   let x=rec(R.apply(s,m),Math.max(0,d-1),d>0?q:q-1,alpha,beta);
   if(maximize){best=Math.max(best,x);alpha=Math.max(alpha,best)}else{best=Math.min(best,x);beta=Math.min(beta,best)}
   if(alpha>=beta){cut=true;break}
  }
  if(!cut&&best>oa&&best<ob)cache.set(k,best);
  return best;
 }
 return {score:rec(after,depth,qdepth,-Infinity,Infinity),nodes,depth,qdepth};
}
function batch(R,s,moves){
 // Common completed depth across every candidate.
 const units=s.b.filter(p=>![".","k","K"].includes(p)).length;
 for(let depth=units===2?3:2;depth>=0;depth--){
  try{return moves.map(m=>({uci:m.uci,...search(R,R.apply(s,m),depth,2)}))}
  catch(e){if(e.message!=="tactical node budget")throw e}
 }
 throw Error("Tactical search budget exhausted");
}
root.Tactical={search,batch,evaluate};
})(typeof module!=="undefined"?module.exports:globalThis);
