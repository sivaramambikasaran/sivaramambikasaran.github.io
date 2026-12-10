/* Same clock/repetition convention as adjudication.py. Raw facts only in shared cache. */
(function(root){
"use strict";
function order(R,s,options,h){
 const metric=a=>{let n=R.apply(s,a.m),repeat=h.some(x=>R.positionKey(x)===R.positionKey(n)),zero=n.half===0;return [-a.v,a.v>0&&zero?0:1,a.v>0?Math.abs(a.dtz||0):a.v<0?-Math.abs(a.dtz||0):0,a.v>0?+repeat:+!repeat]};
 return options.slice().sort((a,b)=>{let x=metric(a),y=metric(b);for(let i=0;i<x.length;i++)if(x[i]!==y[i])return x[i]-y[i];return a.uci.localeCompare(b.uci)});
}
async function value(R,s,h,w,d,load){
 let end=R.terminal(s,h);if(end)return s.t==="w"?end.v:-end.v;
 if(Math.abs(w)!==2)return 0;
 let sign=w>0?1:-1;if(!s.half)return sign;
 let sum=s.half+Math.abs(d);if(sum<100)return sign;if(sum>100)return 0;
 let raw=await load(s),best=-1;
 for(let a of raw){let n=R.apply(s,a.m);let v=-await value(R,n,[...h,n],a.w,a.d,load);best=Math.max(best,v);if(best===1)break}
 return best;
}
async function options(R,s,h,load){
 let raw=await load(s),out=[];
 for(let a of raw){let n=R.apply(s,a.m),hh=[...h,n],v=-await value(R,n,hh,a.w,a.d,load);
 if(v===1&&n.half>=7&&!R.terminal(n,hh)){for(let reply of R.legal(n)){let end=R.terminal(R.apply(n,reply),[...hh,R.apply(n,reply)]);if(end&&end.v===0&&/Threefold|Fifty/.test(end.text)){v=0;break}}}
 out.push({...a,v,dtz:a.d})}
 return order(R,s,out,h)
}
root.Adjudication={order,value,options};
})(typeof module!=="undefined"?module.exports:globalThis);
