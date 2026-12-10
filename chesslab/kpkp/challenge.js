/* Exact outcome first; practical pressure is a secondary training heuristic. */
(function(root){
"use strict";
function rank(a){let [distance,end,good,total,repeats,check,active=0,support=0]=a.meta;return [-a.v,-active,a.v<0?-distance:a.v>0?distance:0,end,total?good/total:1,good,repeats,-support,-check]}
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
root.Challenge={rank,compare,order,raceMetrics};
})(typeof module!=="undefined"?module.exports:globalThis);
