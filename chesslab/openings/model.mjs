import {Chess} from "./vendor/chess.mjs";
export const PILOT=["e2e4","e7e5","g1f3","b8c6","b1c3"];
export const MAX_REPERTOIRE_PLY=30;
export const withinHorizon=path=>path.length<MAX_REPERTOIRE_PLY;
export const STORAGE="chesslab-opening-studio-v1";
export const uci=m=>m.from+m.to+(m.promotion||"");
export function makeGame(path=[]){const g=new Chess();for(const m of path)play(g,m);return g}
export function play(g,u){if(!/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(u))throw Error("Invalid UCI move");return g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]})}
export function legal(g){return new Map(g.moves({verbose:true}).map(m=>[uci(m),m]))}
export function identity(g){return g.fen().split(" ").slice(0,4).join(" ")}
export function validatePV(path,pv){const g=makeGame(path),san=[];for(const u of pv)san.push(play(g,u).san);return san}
export function emptyGraph(){return {version:1,white:{},black:{}}}
export function loadGraph(raw){
 if(!raw)return emptyGraph();
 const v=JSON.parse(raw);if(v.version!==1)throw Error("Unsupported repertoire format");
 const result=emptyGraph();
 for(const color of ["white","black"]){
  if(!v[color]||typeof v[color]!=="object"||Array.isArray(v[color]))throw Error("Invalid graph");
  for(const [fen,edges] of Object.entries(v[color])){
   const g=new Chess(fen+" 0 1"),moves=legal(g);
   if(identity(g)!==fen||!Array.isArray(edges))throw Error("Invalid graph node");
   result[color][fen]=[];
   for(const e of edges){if(!moves.has(e.uci)||result[color][fen].some(x=>x.uci===e.uci))throw Error("Invalid graph edge");
    const next=new Chess(g.fen());play(next,e.uci);if(identity(next)!==e.to)throw Error("Invalid graph target");
    result[color][fen].push({uci:e.uci,to:e.to,san:moves.get(e.uci).san});
   }
  }
 }
 return result;
}
export function addEdge(graph,color,g,u){
 if(!["white","black"].includes(color)||!legal(g).has(u))throw Error("Illegal repertoire move");
 const from=identity(g),next=new Chess(g.fen()),m=play(next,u),edge={uci:u,san:m.san,to:identity(next)};
 const a=graph[color][from]??=[];if(!a.some(x=>x.uci===u))a.push(edge);return edge;
}
export function removeEdge(graph,color,g,u){const key=identity(g);graph[color][key]=(graph[color][key]||[]).filter(e=>e.uci!==u);if(!graph[color][key].length)delete graph[color][key]}
// Opening Explorer uses king-to-rook UCI for castling. Normalize only if
// the corresponding standard king move is legal and actually castles.
export function normalizeMastersMove(g,u,moves=legal(g)){
 if(moves.has(u))return u;
 const alias={e1h1:"e1g1",e1a1:"e1c1",e8h8:"e8g8",e8a8:"e8c8"}[u];
 const m=alias&&moves.get(alias);
 if(m&&(m.san==="O-O"||m.san==="O-O-O"||/^O-O(?:-O)?[+#]$/.test(m.san)))return alias;
 throw Error("Illegal Masters move: "+u);
}
export function parseMasters(raw,g){
 const count=x=>["white","draws","black"].reduce((s,k)=>{if(!Number.isSafeInteger(x[k])||x[k]<0)throw Error("Invalid Masters counts");return s+x[k]},0);
 const total=count(raw),moves=legal(g),seen=new Map();
 if(!Array.isArray(raw.moves))throw Error("Invalid Masters response");
 for(const x of raw.moves){
  const u=normalizeMastersMove(g,x.uci,moves),games=count(x);
  if(games>total)throw Error("Invalid Masters denominator");
  const previous=seen.get(u);
  if(previous){if(["white","draws","black"].some(k=>previous[k]!==x[k]))throw Error("Conflicting duplicate Masters move: "+u);continue}
  seen.set(u,{uci:u,games,white:x.white,draws:x.draws,black:x.black});
 }
 const rows=[...seen.values()];rows.sort((a,b)=>b.games-a.games||a.uci.localeCompare(b.uci));
 return {total,rows,top:rows.slice(0,3).filter(x=>x.games>0)};
}
export function combine(g,engine,masters,cross=[]){
 const moves=legal(g),result=new Map(),ensure=u=>{if(!moves.has(u))throw Error("Illegal recommendation "+u);if(!result.has(u))result.set(u,{uci:u,san:moves.get(u).san});return result.get(u)};
 engine.slice(0,3).forEach((e,i)=>Object.assign(ensure(e.uci),{engineRank:i+1,evaluation:e}));
 (masters?.top||[]).forEach((m,i)=>Object.assign(ensure(m.uci),{mastersRank:i+1}));
 const lookup=new Map((masters?.rows||[]).map(x=>[x.uci,x]));
 for(const row of result.values()){
  row.database=lookup.get(row.uci)||null;
  const other=cross.find(x=>x.uci===row.uci);
  if(other&&!row.evaluation)row.evaluation=other;
 }
 return [...result.values()];
}
export function parseInfo(line){
 if(!line.startsWith("info ")||/\b(?:lowerbound|upperbound)\b/.test(line))return null;
 const depth=line.match(/\bdepth (\d+)/),rank=line.match(/\bmultipv (\d+)/),score=line.match(/\bscore (cp|mate) (-?\d+)/),pv=line.match(/\bpv ((?:[a-h][1-8][a-h][1-8][qrbn]?\s*)+)$/);
 if(!depth||!score||!pv)return null;
 const moves=pv[1].trim().split(/\s+/);return {depth:+depth[1],rank:rank?+rank[1]:1,kind:score[1],value:+score[2],uci:moves[0],pv:moves};
}

/** Deterministic explore prioritizes unsaved replies, then saved replies with no owner's answer. */
export function opponentMove(g,graph,color,rows,mode="explore",exclude=[],random=Math.random){
 const legalMoves=legal(g),saved=graph[color][identity(g)]||[];
 let pool=rows.filter(x=>legalMoves.has(x.uci)&&!exclude.includes(x.uci)&&(x.engineRank||x.mastersRank));
 if(!pool.length)return null;
 if(mode==="engine")return pool.filter(x=>x.engineRank).sort((a,b)=>a.engineRank-b.engineRank)[0]||null;
 if(mode==="masters")return pool.filter(x=>x.mastersRank).sort((a,b)=>a.mastersRank-b.mastersRank)[0]||null;
 if(mode==="random")return pool[Math.min(pool.length-1,Math.floor(random()*pool.length))];
 const priority=x=>{const e=saved.find(e=>e.uci===x.uci);return !e?0:!(graph[color][e.to]||[]).length?1:2};
 return pool.sort((a,b)=>priority(a)-priority(b)||Math.min(a.engineRank||99,a.mastersRank||99)-Math.min(b.engineRank||99,b.mastersRank||99)||(a.engineRank||99)-(b.engineRank||99)||a.uci.localeCompare(b.uci))[0];
}
export const STUDY_STORAGE="chesslab-opening-study-v1";
export function emptyStudy(){return {white:{known:{},prepared:[]},black:{known:{},prepared:[]}}}
export function loadStudy(raw){
 const result=emptyStudy();if(!raw)return result;
 const data=JSON.parse(raw);
 for(const color of ["white","black"]){
  const d=data[color];if(!d||!Array.isArray(d.prepared)||!d.known||typeof d.known!=="object")throw Error("Invalid study metadata");
  for(const p of d.prepared){if(!Array.isArray(p)||p.length>160)throw Error("Invalid prepared path");makeGame(p);result[color].prepared.push(p)}
  for(const [fen,rows] of Object.entries(d.known)){
   const g=new Chess(fen+" 0 1"),moves=legal(g);
   if(identity(g)!==fen||!Array.isArray(rows)||rows.length>24)throw Error("Invalid observed union");
   const seen=new Set();result[color].known[fen]=rows.map(x=>{if(!moves.has(x.uci)||seen.has(x.uci)||!(x.engineRank||x.mastersRank)||[x.engineRank,x.mastersRank].some(n=>n!==undefined&&(!Number.isInteger(n)||n<1||n>3)))throw Error("Invalid observed move");seen.add(x.uci);return {uci:x.uci,engineRank:x.engineRank,mastersRank:x.mastersRank}});
  }
 }
 return result;
}
const samePath=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
export function marked(study,color,path){return study[color].prepared.some(p=>samePath(p,path))}
export function togglePrepared(study,color,path){if(marked(study,color,path))study[color].prepared=study[color].prepared.filter(p=>!samePath(p,path));else study[color].prepared.push([...path])}
function* walkSteps(graph,study,color,root,{limit=400,maxPly=MAX_REPERTOIRE_PLY}={}){
 const queue=[{path:[...root],ancestors:[]}],lines=[],gaps=[];let inspected=0;
 while(queue.length&&inspected<limit){
  const item=queue.shift(),p=item.path,g=makeGame(p),key=identity(g);inspected++;
  const edges=graph[color][key]||[],done=marked(study,color,p),cycle=item.ancestors.includes(key),terminal=g.isGameOver(),bounded=p.length>=Math.min(maxPly,MAX_REPERTOIRE_PLY);
  lines.push({path:p,san:g.history().join(" "),prepared:done,terminal,cycle,bounded,key,owner:g.turn()===(color==="white"?"w":"b")});
  yield;
  if(done||cycle||terminal||bounded)continue;
  const owner=g.turn()===(color==="white"?"w":"b");
  if(owner&&!edges.length)gaps.push({path:p,kind:"owner"});
  if(!owner){
   const known=study[color].known[key];
   if(!known)gaps.push({path:p,kind:"unknown"});
   else for(const row of known)if(!edges.some(e=>e.uci===row.uci))gaps.push({path:[...p,row.uci],kind:"reply"});
  }
  for(const e of edges)queue.push({path:[...p,e.uci],ancestors:[...item.ancestors,key]});
 }
 return {lines,gaps,truncated:queue.length>0};
}
export function walkRepertoire(graph,study,color,root,opts){const iterator=walkSteps(graph,study,color,root,opts);let step;do{step=iterator.next()}while(!step.done);return step.value}
// Yield after a small wall-clock budget; cancel when the board moves or settings change.
export async function walkRepertoireAsync(graph,study,color,root,{signal,...opts}={}){
 const it=walkSteps(graph,study,color,root,opts);let start=performance.now();
 for(;;){if(signal?.aborted)return null;const step=it.next();if(step.done)return step.value;
  if(performance.now()-start>=5){await new Promise(r=>setTimeout(r,0));start=performance.now()}
 }
}


// The graph merges transpositions. Delete the chosen edge globally for this
// colour, pruning only descendants without a surviving external route.
export function deleteBranch(graph,study,color,parent,u){
 if(!["white","black"].includes(color))throw Error("Invalid repertoire colour");
 const from=identity(makeGame(parent)),nodes=graph[color],edge=(nodes[from]||[]).find(e=>e.uci===u);
 if(!edge)return null;
 const descendants=new Set(),visit=(seeds,seen)=>{
  const queue=[...seeds];for(let i=0;i<queue.length;i++){
   const k=queue[i];if(seen.has(k))continue;seen.add(k);
   for(const e of nodes[k]||[])queue.push(e.to)
  }
 };
 visit([edge.to],descendants);
 const removed=new Set([from+"|"+u]);
 removeEdge(graph,color,makeGame(parent),u);
 const anchors=new Set([from,identity(makeGame()),identity(makeGame(PILOT))]);
 for(const [k,edges] of Object.entries(nodes))if(!descendants.has(k))for(const e of edges)if(descendants.has(e.to))anchors.add(e.to);
 const keep=new Set();visit(anchors,keep);
 let removedEdges=1,removedPositions=0;
 for(const k of descendants)if(!keep.has(k)){
  for(const e of nodes[k]||[]){removed.add(k+"|"+e.uci);removedEdges++}
  if(nodes[k]){delete nodes[k];removedPositions++}
  delete study[color].known[k];
 }
 // Prepared paths using any removed edge are no longer prepared. Also clear
 // the chosen parent endpoint, so the removed variation can be explored again.
 const old=study[color].prepared.length;
 study[color].prepared=study[color].prepared.filter(p=>{
  if(samePath(p,parent))return false;
  const g=makeGame();for(const m of p){if(removed.has(identity(g)+"|"+m))return false;play(g,m)}return true
 });
 return {removedEdges,removedPositions,removedPrepared:old-study[color].prepared.length};
}
export function resetRepertoire(graph,study,scope){
 if(!["white","black","both"].includes(scope))throw Error("Invalid reset scope");
 for(const side of scope==="both"?["white","black"]:[scope]){
  graph[side]={};study[side]={known:{},prepared:[]};
 }
}
