import {Chess} from "./vendor/chess.mjs";
export const PILOT=["e2e4","e7e5","g1f3","b8c6","b1c3"];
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
export function parseMasters(raw,g){
 const count=x=>["white","draws","black"].reduce((s,k)=>{if(!Number.isSafeInteger(x[k])||x[k]<0)throw Error("Invalid Masters counts");return s+x[k]},0);
 const total=count(raw),moves=legal(g),seen=new Set();
 if(!Array.isArray(raw.moves))throw Error("Invalid Masters response");
 const rows=raw.moves.map(x=>{if(!moves.has(x.uci)||seen.has(x.uci))throw Error("Illegal or duplicate Masters move");seen.add(x.uci);const games=count(x);if(games>total)throw Error("Invalid Masters denominator");return {uci:x.uci,games,white:x.white,draws:x.draws,black:x.black}});
 rows.sort((a,b)=>b.games-a.games||a.uci.localeCompare(b.uci));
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
