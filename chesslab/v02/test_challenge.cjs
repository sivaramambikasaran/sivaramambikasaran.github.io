const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),C=require("./core.js")();
const T=Object.fromEntries(["P","Q","R"].map(k=>[k,fs.readFileSync(path.join(__dirname,"table-"+k+".js"),"utf8").split("'")[1]]));
const data=JSON.parse(fs.readFileSync(path.join(__dirname,"positions.json"),"utf8"));
let changed=0,black=0,draw=0,win=0,terminal=0;
for(const p of data){let s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind},seen=new Map(),half=0;
for(let i=0;i<500;i++){
 if(!s||["B","N"].includes(s.kind)||!C.legal(s).length){if(!p.t)assert.ok(s&&C.checked(s)&&!C.legal(s).length,"winning exercise did not mate");terminal++;break}
 let key=s.kind+":"+C.encode(s),n=(seen.get(key)||0)+1;seen.set(key,n);if(n>=3||half>=100){assert.equal(p.t,1,"winning policy repeated/drew");terminal++;break}
 let computer=s.t!==p.t,m=computer?C.challenge(s,T,seen):C.best(s,T);assert.ok(m);
 assert.ok(C.optimal(s,T).some(x=>x.uci===m.uci));
 if(computer){black++;if(p.t)draw++;else win++;let rank=C.challengeRank(s,m,T,seen);for(let a of C.optimal(s,T))assert.ok(C.compareRank(rank,C.challengeRank(s,a,T,seen))<=0);if(C.best(s,T).uci!==m.uci)changed++}
 half=s.kind==="P"&&m.f===s.p||!m.s?0:half+1;s=m.s;
 if(i===499)throw Error("Nonterminating "+p.id);
}}
assert.equal(terminal,200);assert.ok(changed>0);
console.log(JSON.stringify({positions:200,computerReplies:black,winningExercisesReplies:win,drawingExercisesReplies:draw,changedFromPreviousPolicy:changed,terminal}));
