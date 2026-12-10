/* Original ChessLab three-piece retrograde engine */
function core(){
const SIZE=393216,FULL=524288, alphabet="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_",x=s=>s%8,y=s=>s>>3,near=(a,b)=>Math.max(Math.abs(x(a)-x(b)),Math.abs(y(a)-y(b)))<=1,adj=Array.from({length:64},(_,a)=>Array.from({length:64},(_,b)=>b).filter(b=>a!==b&&near(a,b)));
const attack=(s,b)=>{let dx=x(b)-x(s.p),dy=y(b)-y(s.p);if(s.kind==="P")return dy===1&&Math.abs(dx)===1;if(s.kind==="N")return Math.abs(dx*dy)===2;if(s.kind==="B"&&Math.abs(dx)!==Math.abs(dy))return false;if(!dx&&!dy||!(dx===0||dy===0||(["Q","B"].includes(s.kind)&&Math.abs(dx)===Math.abs(dy))))return false;let d=Math.sign(dx)+8*Math.sign(dy);for(let c=s.p+d;c!==b;c+=d)if(c===s.w)return false;return true};
const encode=s=>((((s.p-(s.kind==="P"?8:0))*64+s.w)*64+s.b)*2+s.t),decode=(i,kind)=>({t:i%2,b:(i>>1)%64,w:(i>>7)%64,p:(i>>13)+(kind==="P"?8:0),kind});
const valid=s=>s.w!==s.p&&s.b!==s.p&&!near(s.w,s.b)&&!(s.t===0&&attack(s,s.b)),checked=s=>s.t===1&&attack(s,s.b),square=i=>"abcdefgh"[x(i)]+(y(i)+1);
function legal(s){const {w,b,p,t,kind}=s,out=[];const add=(a,f,to,promo="")=>out.push({s:a,f,to,promo,uci:square(f)+square(to)+promo.toLowerCase()});
if(t===0){for(const d of adj[w])if(d!==p&&!near(d,b))add({...s,w:d,t:1},w,d);
if(kind==="P"){let d=p+8;if(d!==w&&d!==b){if(d>=56){for(let k of ["Q","R","B","N"])add({...s,p:d,t:1,kind:k},p,d,k)}else{add({...s,p:d,t:1},p,d);if(y(p)===1&&d+8!==w&&d+8!==b)add({...s,p:d+8,t:1},p,d+8)}}}
else{let dirs=kind==="Q"?[[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]:[[1,0],[-1,0],[0,1],[0,-1]];for(const [dx,dy] of dirs)for(let a=x(p)+dx,c=y(p)+dy;a>=0&&a<8&&c>=0&&c<8;a+=dx,c+=dy){let d=a+8*c;if(d===w||d===b)break;add({...s,p:d,t:1},p,d)}}}
else for(const d of adj[b])if(!near(d,w)&&(d===p||!attack(s,d)))add(d===p?null:{...s,b:d,t:0},b,d);return out}
function fen(s){let rows=[];for(let r=7;r>=0;r--){let row="",n=0;for(let f=0;f<8;f++){let i=r*8+f,c=i===s.w?"K":i===s.b?"k":i===s.p?s.kind:"";if(c){if(n){row+=n;n=0}row+=c}else n++}if(n)row+=n;rows.push(row)}return rows.join("/")+(s.t?" b":" w")+" - - 0 1"}
function solve(kind,tables={}){let N=kind==="P"?SIZE:FULL,v=new Uint8Array(N),rem=new Uint8Array(N),counts=new Uint32Array(N),q=new Int32Array(N),tail=0,front=0,nlegal=0;
const terminal=m=>!m.s||["B","N"].includes(m.s.kind)?1:m.s.kind!==kind?(tables[m.s.kind][encode(m.s)]>1?3:1):0;function push(i,a){if(v[i]===1){v[i]=a;q[tail++]=i}}
for(let i=0;i<N;i++){let s=decode(i,kind);if(!valid(s))continue;v[i]=1;nlegal++;let ms=legal(s);rem[i]=ms.length;let immediate=false;for(let m of ms){let tv=terminal(m);if(tv>1){immediate=true;rem[i]--}else if(!tv)counts[encode(m.s)]++}if(s.t===0&&immediate)push(i,3);if(s.t===1&&!ms.length&&checked(s))push(i,2)}
q.subarray(0,tail).sort((a,b)=>v[a]-v[b]);let offset=new Uint32Array(N+1);for(let i=0;i<N;i++)offset[i+1]=offset[i]+counts[i];let pred=new Int32Array(offset[N]);counts.fill(0);for(let i=0;i<N;i++)if(v[i])for(let m of legal(decode(i,kind)))if(m.s&&m.s.kind===kind){let j=encode(m.s);if(!v[j])throw Error("invalid successor");pred[offset[j]+counts[j]++]=i}
while(front<tail){let j=q[front++];for(let k=offset[j];k<offset[j+1];k++){let i=pred[k];if(v[i]===1&&(i%2===0||--rem[i]===0))push(i,v[j]+1)}}
let wins=0,draws=0,max=0;for(let i=0;i<N;i++)if(v[i]){let s=decode(i,kind),ms=legal(s),next=ms.map(m=>terminal(m)||(v[encode(m.s)]>1?v[encode(m.s)]+1:1)),w=next.filter(n=>n>1),e=!ms.length?(checked(s)?2:1):s.t===0?(w.length?Math.min(...w):1):w.length===ms.length?Math.max(...w):1;if(v[i]!==e)throw Error("Bellman "+kind+" "+i);if(v[i]>1){wins++;max=Math.max(max,v[i]-2)}else draws++}
return {vals:v,stats:{kind,legal:nlegal,wins,draws,max}}}
function score(s,tables){if(!s||["B","N"].includes(s.kind))return 1;let v=tables[s.kind][encode(s)];return typeof v==="string"?alphabet.indexOf(v):v}
function optimal(s,tables){let win=score(s,tables)>1;return legal(s).filter(m=>(score(m.s,tables)>1)===win)}
function best(s,tables){let ms=optimal(s,tables),distance=m=>m.s&&m.s.kind===s.kind?score(m.s,tables):0;return ms.sort((a,b)=>score(s,tables)>1?(s.t?distance(b)-distance(a):distance(a)-distance(b))||a.uci.localeCompare(b.uci):a.uci.localeCompare(b.uci))[0]||null}
// A separate training policy: preserve exact WDL, prolong losses, then
// minimise the learner's proportion/number of outcome-preserving replies.
// The original best() remains the reproducible reference generator.
function challengeRank(s,m,tables,seen=new Map()){
 const next=m.s,legalReplies=next&&!["B","N"].includes(next.kind)?legal(next):[];
 const end=!legalReplies.length||(next&&(seen.get(next.kind+":"+encode(next))||0)>=2);
 const good=legalReplies.filter(a=>(score(a.s,tables)>1)===(score(next,tables)>1)).length;
 const win=score(s,tables)>1;
 const distance=win&&next&&next.kind===s.kind?score(next,tables):0;
 // Computer is canonical Black in won positions, canonical White in draws.
 return [win?(s.t?-distance:distance):0,end?1:0,legalReplies.length?good/legalReplies.length:1,good,next&&(seen.get(next.kind+":"+encode(next))||0)||0,next&&checked(next)?-1:0];
}
function compareRank(a,b){for(let i=0;i<a.length;i++)if(a[i]!==b[i])return a[i]-b[i];return 0}
function challenge(s,tables,seen=new Map()){return optimal(s,tables).map(m=>({m,r:challengeRank(s,m,tables,seen)})).sort((a,b)=>compareRank(a.r,b.r)||a.m.uci.localeCompare(b.m.uci))[0]?.m||null}
// Policy 7: same WDL and progress tier as the existing three-piece challenge.
// Two learner decisions; pessimistic over all correct learner alternatives.
// Repeated positions and routine mating phases add no precision credit.
function precisionChoice(s,tables,seen=new Map(),limit=256){
 const ordered=optimal(s,tables).map(m=>({m,r:challengeRank(s,m,tables,seen)})).sort((a,b)=>compareRank(a.r,b.r)||a.m.uci.localeCompare(b.m.uci));
 if(!ordered.length)return {m:null};
 const baseline=ordered[0],group=ordered.filter(a=>a.r[0]===baseline.r[0]&&a.r[1]===baseline.r[1]);
 if(group.length<2||s.kind!=="P")return {m:baseline.m,contested:false};
 let remaining=limit,learner=1-s.t,exhausted=false;
 const counts=new Map(seen),id=n=>n.kind+":"+encode(n);
 // Caller histories include current position; guard standalone calls too.
 if(!counts.has(id(s)))counts.set(id(s),1);
 function visit(n,depth){
  if(!n||n.kind!=="P"||depth===0||counts.has(id(n)))return 0;
  const ms=legal(n);if(!ms.length)return 0;
  if(remaining<=0){exhausted=true;return 0}remaining--;
  const good=optimal(n,tables).sort((a,b)=>a.uci.localeCompare(b.uci)),white=n.t===learner;
  if(!good.length)throw Error("Missing exact KPK alternatives");
  let demand=white&&ms.length>1?Math.floor(100*(ms.length-good.length)/ms.length)+(good.length===1?100:0):0;
  if(white&&depth===1)return demand;
  counts.set(id(n),1);
  let values=[];
  for(const m of good){values.push(visit(m.s,depth-Number(white)));if(exhausted)break}
  counts.delete(id(n));
  return white?demand+Math.min(...values):Math.max(...values)
 }
 const scores=new Map();
 for(const a of group.slice().sort((a,b)=>a.m.uci.localeCompare(b.m.uci))){
  scores.set(a.m.uci,visit(a.m.s,2));
  if(exhausted)return {m:baseline.m,contested:true,fallback:true}
 }
 const chosen=group.slice().sort((a,b)=>scores.get(b.m.uci)-scores.get(a.m.uci)||compareRank(a.r,b.r)||a.m.uci.localeCompare(b.m.uci))[0];
 return {m:chosen.m,contested:true,fallback:false,score:scores.get(chosen.m.uci),baselineScore:scores.get(baseline.m.uci),changed:chosen.m.uci!==baseline.m.uci}
}
function challenge7(s,tables,seen=new Map()){return precisionChoice(s,tables,seen).m}
function san(s,m){let z=(m.f===s.p?s.kind==="P"?"":s.kind:"K")+(m.s===null?"x":"")+square(m.to)+(m.promo?"="+m.promo:"");if(m.s&&checked(m.s))z+=["B","N"].includes(m.s.kind)||legal(m.s).length?"+":"#";return z}
return {SIZE,FULL,alphabet,x,y,encode,decode,valid,checked,square,legal,fen,solve,score,optimal,best,challenge,challenge7,precisionChoice,challengeRank,compareRank,san};}
if(typeof module!=='undefined')module.exports=core;
