import {makeGame,identity,legal,marked,MAX_REPERTOIRE_PLY} from "./model.mjs";
export const PLAN_LIMIT=400,LOOKUP_BUDGET=8;
const abort=signal=>{if(signal?.aborted)throw new DOMException("Coverage scan cancelled","AbortError")};
const cmp=(a,b)=>b.ply-a.ply||(a.rank??99)-(b.rank??99)||(b.frequency??0)-(a.frequency??0)||a.path.join(" ").localeCompare(b.path.join(" "))||(a.uci||"").localeCompare(b.uci||"");
// Source counts remain separate. Frequency is the maximum *individual-source*
// frequency, a ranking heuristic, not a pooled or estimated encounter probability.
export async function scanCoverage(graph,study,color,root,readSources,{minMove=10,limit=PLAN_LIMIT,signal,yieldTask=()=>new Promise(r=>setTimeout(r,0))}={}){
 if(!["white","black"].includes(color)||!Number.isInteger(minMove)||minMove<1||minMove>15||!Number.isInteger(limit)||limit<1||limit>2000)throw Error("Invalid coverage scope");
 const stack=[{path:root.slice(),ancestors:[]}],seen=new Set(),gaps=new Map(),lookups=new Map(),depths=new Map(),stopped={prepared:0,terminal:0,horizon:0,cycle:0};let visited=0;
 while(stack.length&&visited<limit){
  abort(signal);const {path,ancestors}=stack.pop(),g=makeGame(path),key=identity(g),ply=path.length;visited++;
  if(visited%8===0){await yieldTask();abort(signal)}
  if(g.isGameOver()){stopped.terminal++;continue}
  if(ply>=MAX_REPERTOIRE_PLY){stopped.horizon++;continue}
  if(marked(study,color,path)){stopped.prepared++;continue}
  if(ancestors.includes(key)){stopped.cycle++;continue}
  const edges=graph[color][key]||[],moves=legal(g),owner=g.turn()===(color==="white"?"w":"b");
  // Use depth-first traversal so bounded scans can reach the long tail.
  // Distinct path histories are traversed for path-specific prepared markers.
  for(let i=edges.length-1;i>=0;i--)if(moves.has(edges[i].uci))stack.push({path:[...path,edges[i].uci],ancestors:[...ancestors,key]});
  const move=Math.floor(ply/2)+1,id=ply+"|"+key;
  if(move<minMove||seen.has(id))continue;seen.add(id);
  const src=readSources(path,g),byMove=new Map();
  for(const [source,data] of src.databases||[]){
   if(!data||!Number.isSafeInteger(data.total)||data.total<=0)continue;
   for(const [i,row] of (data.top||[]).slice(0,3).entries()){
    if(!moves.has(row.uci)||!Number.isSafeInteger(row.games)||row.games<=0||row.games>data.total)continue;
    const a=byMove.get(row.uci)||[];a.push({source,rank:i+1,games:row.games,total:data.total});byMove.set(row.uci,a)
   }
  }
  const candidates=[...byMove].map(([uci,evidence])=>({uci,san:moves.get(uci).san,evidence,rank:Math.min(...evidence.map(e=>e.rank)),frequency:Math.max(...evidence.map(e=>e.games/e.total))})).sort((a,b)=>a.rank-b.rank||b.frequency-a.frequency||a.uci.localeCompare(b.uci));
  const d=depths.get(move)||{move,positions:0,withEvidence:0,ownerGaps:0,unknownOpponent:0,observedReplies:0,savedReplies:0};depths.set(move,d);
  d.positions++;if(candidates.length)d.withEvidence++;
  const common={path,ply,key,move};
  if(owner){
   if(!edges.length){d.ownerGaps++;gaps.set(id+"|owner",{...common,kind:"owner",candidates})}
  }else if(!candidates.length){
   d.unknownOpponent++;gaps.set(id+"|unknown",{...common,kind:"unknown",candidates:[]})
  }else{
   for(const c of candidates){
    d.observedReplies++;if(edges.some(e=>e.uci===c.uci)){d.savedReplies++;continue}
    gaps.set(id+"|"+c.uci,{...common,...c,kind:"reply"})
   }
  }
  if(src.canQueryMasters&&!src.mastersQueried&&!lookups.has(key)){
   lookups.set(key,{...common,missing:!candidates.length,ownerGap:owner&&!edges.length})
  }
 }
 abort(signal);
 const rankGap=(a,b)=>cmp(a,b)||a.kind.localeCompare(b.kind);
 return {visited,truncated:stack.length>0,stopped,depths:[...depths.values()].sort((a,b)=>a.move-b.move),gaps:[...gaps.values()].sort(rankGap),lookups:[...lookups.values()].sort((a,b)=>Number(b.missing)-Number(a.missing)||Number(b.ownerGap)-Number(a.ownerGap)||cmp(a,b))}
}
