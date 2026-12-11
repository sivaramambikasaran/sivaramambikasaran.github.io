"use strict";
// Read existing records without writing, resetting or migrating any storage key.
function read(key){const x=JSON.parse(localStorage.getItem(key)||"[]");if(!Array.isArray(x))throw Error("Invalid attempts");return x}
function render(){
 for(const [n,key,match,total] of [[1,"chesslab-capablanca-practice-v1",/^CF1921-I-0[123]-00[1-9]$|^CF1921-I-03-010$/,10],[2,"chesslab-capablanca-II-practice-v1",/^CF1921-II-(15-39|16-4[012])$/,4]]){
  const node=document.getElementById("chapter-"+n+"-progress");
  try{const latest=new Map();for(const a of read(key))if(a&&!a.abandoned&&match.test(a.id))latest.set(a.id,a);node.textContent=[...latest.values()].filter(a=>a.success&&a.unassisted).length+" / "+total+" modern endgames solved unassisted (latest completed attempt)"}catch{node.textContent="Practice progress unavailable on this browser."}
 }
 const node=document.getElementById("chapter-3-progress");try{const ids=new Set(read("chesslab-middlegame-practice-pilot-v1").filter(a=>a?.ended&&/^CF1921-III-(17-4[345]|18-4[67]|19-4[89])$/.test(a.id)).map(a=>a.id));node.textContent=ids.size+" / 7 positions attempted in modern practice"}catch{node.textContent="Practice progress unavailable on this browser."}
}
window.addEventListener("pageshow",render);window.addEventListener("storage",render);render();