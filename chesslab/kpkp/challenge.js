/* Exact outcome first; practical pressure is a secondary training heuristic. */
(function(root){
"use strict";
function rank(a){let [distance,end,good,total,repeats,check,active=0,support=0,retained=0,material=0,tactical=0,defended=retained,precision=0]=a.meta;return [-a.v,-tactical,-defended,-retained,-active,-material,a.v<0?-distance:a.v>0?distance:0,end,-precision,total?good/total:1,good,repeats,-support,-check]}
// Conservative one-ply material floor, including legal White captures.
function retention(R,next,end){
 const values={p:1,n:3,b:3,r:5,q:9};
 const measure=s=>{let n=0,v=0;for(let p of s.b)if(values[p]){n++;v+=values[p]}return [n,v]};
 const replies=end?[]:R.legal(next);
 const scores=[measure(next),...replies.map(m=>measure(R.apply(next,m)))];
 return [Math.min(...scores.map(x=>x[0])),Math.min(...scores.map(x=>x[1]))]
}
// A capture is not free if Black can legally recapture the capturing piece
// for at least the material lost. This is a secondary, one-recapture heuristic,
// not a replacement for full tactical search or root WDL.
function defendedRetention(R,next,end){
 const W={p:100,n:320,b:330,r:500,q:900,k:100000};
 let count=next.b.filter(p=>p!=="k"&&R.color(p)==="b").length,best=count;
 if(end)return best;
 for(let m of R.legal(next)){
  let victim=m.flag==="ep"?"p":next.b[m.to];
  if(R.color(victim)!=="b")continue;
  let after=R.apply(next,m),capturer=after.b[m.to];
  const recaptured=R.legal(after).some(x=>(x.to===m.to||x.flag==="ep"&&x.to+8===m.to)&&W[capturer.toLowerCase()]>=W[victim]);
  if(!recaptured)best=Math.min(best,count-1);
 }
 return best
}
function raceMetrics(R,s,m,next,end){
 const old=s.b.indexOf("p"),wp=s.b.indexOf("P"),bp=next.b.indexOf("p");
 const race=old>=0&&(old>>3)<=4&&(wp>=0&&(wp>>3)>=3||s.b.includes("Q")||s.b.includes("R"));
 if(!race)return [0,0];
 let pawn=s.b[m.f]==="p",active=0,support=0;
 if(pawn&&!end){
  if(m.promo==="q")active=3;
  else if(m.promo)active=2;
  else if(bp>=0&&R.legal(next).some(x=>x.to!==bp&&!(x.flag==="ep"&&x.to-8===bp)))active=(bp>>3)===1?2:1;
 }
 if(!pawn&&bp>=0){let distance=(a,b)=>Math.max(Math.abs(a%8-b%8),Math.abs((a>>3)-(b>>3)));support=distance(s.b.indexOf("k"),old)-distance(next.b.indexOf("k"),bp)}
 return [active,support];
}
function compare(a,b){let x=rank(a),y=rank(b);for(let i=0;i<x.length;i++)if(x[i]!==y[i])return x[i]-y[i];return a.uci<b.uci?-1:a.uci>b.uci?1:0}
function order(a){return a.slice().sort(compare)}
root.Challenge={rank,compare,order,raceMetrics,retention,defendedRetention};
})(typeof module!=="undefined"?module.exports:globalThis);
