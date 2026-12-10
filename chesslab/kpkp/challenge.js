/* Exact outcome first; practical pressure is a secondary training heuristic. */
(function(root){
"use strict";
function rank(a){let [distance,end,good,total,repeats,check]=a.meta;return [-a.v,a.v<0?-distance:a.v>0?distance:0,end,total?good/total:1,good,repeats,-check]}
function compare(a,b){let x=rank(a),y=rank(b);for(let i=0;i<x.length;i++)if(x[i]!==y[i])return x[i]-y[i];return a.uci<b.uci?-1:a.uci>b.uci?1:0}
function order(a){return a.slice().sort(compare)}
root.Challenge={rank,compare,order};
})(typeof module!=="undefined"?module.exports:globalThis);
