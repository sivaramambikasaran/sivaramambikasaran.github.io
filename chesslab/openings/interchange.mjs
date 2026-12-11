import {MAX_REPERTOIRE_PLY,makeGame,identity,uci,legal,addEdge,loadGraph,marked,walkRepertoire} from "./model.mjs";
const sideOK=c=>{if(!["white","black"].includes(c))throw Error("Invalid repertoire colour")};
const edges=(graph,color,g)=>graph[color][identity(g)]||[];
// Strict bounded interchange: validate all SAN, including moves past the study
// horizon; retain all RAV branches up to ply 30. Never mutate the input graph.
export function importRepertoirePGN(graph,color,text){
 sideOK(color);
 if(typeof text!=="string"||text.length>5_000_000)throw Error("PGN exceeds the 5 MB study limit");
 const next=loadGraph(JSON.stringify(graph));
 text=text.replace(/^\uFEFF/,"");
 const lex=/(?:\s+|%[^\r\n]*|;[^\r\n]*|\{[^}]*\}|\[[A-Za-z0-9_]+\s+"(?:\\.|[^"\\])*"\s*\]|\(|\)|\$\d+|1\/2-1\/2|1-0|0-1|\*|\d+\.(?:\.\.)?|[^\s()[\]{};$]+)/gy;
 let path=[],g=makeGame(),stack=[],games=0,moves=0,added=0,beyond=0,hasMoves=false;
 const finish=()=>{if(hasMoves)games++;path=[];g=makeGame();hasMoves=false};
 for(let pos=0;pos<text.length;){
  lex.lastIndex=pos;const m=lex.exec(text);
  if(!m)throw Error("Malformed PGN near character "+(pos+1));
  const tok=m[0];pos=lex.lastIndex;
  if(/^\s|^[%;{]/.test(tok)||/^\$\d+$|^\d+\.(?:\.\.)?$|^[!?]+$/.test(tok))continue;
  if(tok.startsWith("[")){
   if(stack.length||hasMoves)throw Error("Expected game result before another PGN header");
   const tag=tok.match(/^\[([A-Za-z0-9_]+)\s+"((?:\\.|[^"\\])*)"\s*\]$/);
   if(!tag)throw Error("Malformed PGN tag");
   if(tag[1]==="FEN"||(tag[1]==="SetUp"&&tag[2]!=="0")||(tag[1]==="Variant"&&tag[2].toLowerCase()!=="standard"))throw Error("Only standard-start chess PGNs are supported");
   continue
  }
  if(tok==="("){
   if(!path.length||stack.length>=64)throw Error("Invalid or too deeply nested variation");
   stack.push(path.slice());path=path.slice(0,-1);g=makeGame(path);continue
  }
  if(tok===")"){
   if(!stack.length)throw Error("Unmatched closing variation");
   path=stack.pop();g=makeGame(path);continue
  }
  if(["1-0","0-1","1/2-1/2","*"].includes(tok)){
   if(stack.length)throw Error("Result inside a variation is unsupported");
   finish();continue
  }
  if(++moves>200000||path.length>=600)throw Error("PGN move budget exceeded");
  let mv;const before=g.fen();
  try{mv=g.move(tok.replace(/[!?]+$/,"").replace(/^0-0-0/,"O-O-O").replace(/^0-0/,"O-O"),{strict:true})}catch{throw Error("Invalid SAN "+tok+" after "+path.length+" plies")}
  const u=uci(mv);
  if(path.length<MAX_REPERTOIRE_PLY){
   const parent=makeGame(path);
   if(parent.fen()!==before)throw Error("PGN history mismatch");
   if(!edges(next,color,parent).some(e=>e.uci===u)){addEdge(next,color,parent,u);added++}
  }else beyond++;
  path.push(u);hasMoves=true
 }
 if(stack.length)throw Error("Unclosed PGN variation");
 finish();if(!games||!moves)throw Error("No legal game moves found");
 return {graph:next,games,moves,added,beyond}
}
export function exportRepertoirePGN(graph,color,root,{maxNodes=20000,maxLines=2000}={}){
 sideOK(color);if(root.length>=MAX_REPERTOIRE_PLY)throw Error("Root is outside the preparation horizon");
 if(!edges(graph,color,makeGame(root)).length)throw Error("No saved branches at this study root");
 const leaves=[],stack=[root.slice()];let visited=0;
 while(stack.length){
  if(++visited>maxNodes)throw Error("PGN export exceeds path budget; export a smaller root or use JSON backup");
  const p=stack.pop(),g=makeGame(p);
  const next=p.length>=MAX_REPERTOIRE_PLY||g.isGameOver()?[]:edges(graph,color,g);
  if(!next.length){leaves.push(p);if(leaves.length>maxLines)throw Error("PGN export exceeds line budget; use JSON backup");continue}
  for(let i=next.length-1;i>=0;i--)stack.push([...p,next[i].uci])
 }
 const pgn=leaves.map((p,i)=>{
  const sans=makeGame(p).history(),tokens=sans.map((san,j)=>j%2?san:(j/2+1)+". "+san);
  return '[Event "ChessLab '+color+' repertoire '+(i+1)+'"]\n[Site "?"]\n[Date "????.??.??"]\n[Round "?"]\n[White "?"]\n[Black "?"]\n[Result "*"]\n\n'+tokens.join(" ")+" *\n"
 }).join("\n");
 return {pgn,lines:leaves.length,visited}
}
// Distinguish observed-reply coverage from unknown positions and user judgments.
export function coverageMetrics(graph,study,color,root,{limit=400,report=walkRepertoire(graph,study,color,root,{limit})}={}){
 sideOK(color);
 const known=new Map(),unknown=new Set(),ownerGaps=new Set(),positions=new Set();
 let markedEndpoints=0,terminal=0,horizon=0,cycles=0;
 for(const l of report.lines){
  const g=l.key?null:makeGame(l.path),k=l.key||identity(g);positions.add(k);
  if(l.prepared){markedEndpoints++;continue}
  if(l.terminal){terminal++;continue}
  if(l.bounded){horizon++;continue}
  if(l.cycle){cycles++;continue}
  const e=graph[color][k]||[],owner=l.owner??(g.turn()===(color==="white"?"w":"b"));
  if(owner){if(!e.length)ownerGaps.add(k);continue}
  const rows=study[color].known[k];
  if(!rows||!rows.length){unknown.add(k);continue}
  for(const r of rows)known.set(k+"|"+r.uci,e.some(x=>x.uci===r.uci))
 }
 return {visited:report.lines.length,positions:positions.size,observedReplies:known.size,savedReplies:[...known.values()].filter(Boolean).length,unknown:unknown.size,ownerGaps:ownerGaps.size,markedEndpoints,terminal,horizon,cycles,truncated:report.truncated}
}
