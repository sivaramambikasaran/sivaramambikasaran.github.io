import {PILOT,MAX_REPERTOIRE_PLY,withinHorizon,STORAGE,makeGame,play,legal,identity,uci,emptyGraph,loadGraph,addEdge,removeEdge,deleteBranch,resetRepertoire,combine,opponentMove,STUDY_STORAGE,emptyStudy,loadStudy,marked,togglePrepared,walkRepertoire} from "./model.mjs?v=manage13";
import {analyze,masters} from "./sources.mjs?v=horizon7";
import {lookupPack,installPack,restorePack} from "./knowledge-pack.mjs?v=pack9";
const $=id=>document.getElementById(id);
let path=[...PILOT],game=makeGame(path),graph=emptyGraph(),selected="",pending=[],epoch=0,controller=null,rows=[],db=null;
try{graph=loadGraph(localStorage.getItem(STORAGE))}catch(e){$("notice").textContent="Saved repertoire could not be loaded: "+e.message}
let study=emptyStudy(),root=[...PILOT],excluded=[],completeUnion=false,providersSettled=false;
let prefetchTimer=null,prefetchController=null,treeTimer=null;
try{study=loadStudy(localStorage.getItem(STUDY_STORAGE))}catch(e){$("notice").textContent="Study metadata not loaded: "+e.message}
function atHorizon(){return !withinHorizon(path)}
function ownerTurn(){return game.turn()===(color()==="white"?"w":"b")}
function automatic(){return $("auto").checked}
function saveStudy(){try{localStorage.setItem(STUDY_STORAGE,JSON.stringify(study));return true}catch(e){notice("Study metadata not saved: "+e.message);return false}}
function color(){return $("color").value}
function notice(t){$("notice").textContent=t}
function persist(){try{localStorage.setItem(STORAGE,JSON.stringify(graph));return true}catch(e){notice("Repertoire not saved: "+e.message);return false}}
function invalidate(){clearTimeout(prefetchTimer);prefetchController?.abort();prefetchController=null;epoch++;controller?.abort();controller=null;rows=[];db=null;completeUnion=false;providersSettled=false;$("sources").textContent="Select Analyse for this position.";$("recommendations").replaceChildren();$("promote").hidden=true;pending=[]}
function go(p,{follow=false,skip=[],nextGame=null}={}){invalidate();path=[...p];game=nextGame||makeGame(path);selected="";excluded=skip;render();if(follow&&automatic()&&!atHorizon()&&!game.isGameOver()&&!marked(study,color(),path))run(null,{autoPlay:!ownerTurn()})}
function choose(u,{computer=false,follow=true,provenance=""}={}){try{if(atHorizon())throw Error("15-move repertoire horizon reached");if(game.isGameOver())throw Error("Game over — go back to continue");const m=legal(game).get(u);if(!m)throw Error("Illegal move");clearUndo();addEdge(graph,color(),game,u);const saved=persist(),san=m.san;play(game,u);go([...path,u],{follow,nextGame:game});if(saved)notice((computer?"Opponent played "+san+". ":"")+"Saved continuation."+(atHorizon()?" 15-move horizon reached.":""));if(computer)$("last-reply").textContent="Opponent played "+san+(provenance?" · "+provenance:"")+"."}catch(e){notice(e.message)}}
function readCustom(){let s=$("custom").value.trim();if(legal(game).has(s))return s;const g=makeGame(path),m=g.move(s,{strict:true});return uci(m)}
function makeButton(t,fn){let b=document.createElement("button");b.textContent=t;b.onclick=fn;return b}
function render(){
 const board=$("board");board.replaceChildren();const end=atHorizon(),over=game.isGameOver(),targets=end||!selected?[]:[...legal(game).values()].filter(m=>m.from===selected).map(m=>m.to);
 for(let r=8;r>=1;r--)for(let f=0;f<8;f++){
  const sq="abcdefgh"[f]+r,p=game.get(sq),b=makeButton("",()=>click(sq));b.className=((8-r+f)%2?"dark":"light")+(sq===selected?" selected":"")+(targets.includes(sq)?" target":"");
  b.disabled=end;b.dataset.square=sq;b.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));
  if(p){const img=document.createElement("img");img.src="../v02/pieces/"+p.color+p.type.toUpperCase()+".svg";img.alt="";b.append(img)}
  if(r===1||f===0){const l=document.createElement("small");l.textContent=sq;b.append(l)}board.append(b);
 }
 $("turn").textContent=(game.turn()==="w"?"White":"Black")+" to move"+(game.isCheck()?" · Check":"")+(over?" · Game over":"");
 $("history").textContent=game.history().map((s,i)=>(i%2===0?Math.floor(i/2)+1+". ":"")+s).join(" ");
 $("fen").textContent=game.fen();$("back").disabled=!path.length;
 const saved=$("saved");saved.replaceChildren();
 for(const e of graph[color()][identity(game)]||[]){const line=document.createElement("div");line.append(makeButton(e.san,()=>go([...path,e.uci])),makeButton("Remove "+e.san,()=>requestDelete([...path],e.uci,e.san)));saved.append(line)}
 $("stats").textContent=Object.keys(graph[color()]).length+" saved positions · "+Object.values(graph[color()]).flat().length+" continuations";
 $("analyze").disabled=end||over;$("opponent-play").disabled=end||ownerTurn()||over;$("add").disabled=end||over;$("eval-custom").disabled=end||over;$("horizon").textContent=Math.min(path.length,MAX_REPERTOIRE_PLY)+" / 30 plies"+(path.length>MAX_REPERTOIRE_PLY?" · legacy branch beyond scope":"");
 $("role").textContent=atHorizon()?"15-move horizon reached — mark prepared or explore another branch.":ownerTurn()?"Your turn — choose a repertoire move.":"Opponent's turn — ChessLab selects a reply, or you may override.";
 $("mark").textContent=marked(study,color(),path)?"Unmark prepared endpoint":"Mark variation prepared";
 $("another").disabled=!lastOpponent()||!withinHorizon(lastOpponent().parent);
 scheduleTree();renderRows();
}
function lastOpponent(){
 for(let i=path.length-1;i>=root.length;i--)if((i%2===0?"white":"black")!==color())return {parent:path.slice(0,i),move:path[i]};
 return null;
}
// Coalesce secondary tree work after interactive board updates; next-gap
// recomputes synchronously when explicitly requested, so stale display cannot choose a stale gap.
function scheduleTree(){
 clearTimeout(treeTimer);
 $("coverage").textContent="Updating preparation coverage…";
 $("next-gap").disabled=true;
 treeTimer=setTimeout(()=>{treeTimer=null;renderTree()},180);
}
function renderTree(){
 const tree=$("tree"),info=walkRepertoire(graph,study,color(),root);
 tree.replaceChildren();
 $("coverage").textContent=info.gaps.length+" known preparation gaps · "+study[color()].prepared.length+" marked endpoints"+(info.truncated?" · traversal capped":"")+" (not exhaustive coverage)";
 const visible=info.lines.slice(0,100),nodes=new Map();
 for(const entry of visible){
  const key=entry.path.join(" "),parent=entry.path.slice(0,-1).join(" "),last=entry.san.split(" ").at(-1)||"Starting position";
  const label=(entry.prepared?"✓ ":"")+(entry.path.length===root.length?(entry.san||"Starting position"):Math.ceil(entry.path.length/2)+(entry.path.length%2?". ":"... ")+last)+(entry.bounded?" · horizon":"");
  const branch=document.createElement("details"),summary=document.createElement("summary"),children=document.createElement("div");
  branch.className="variation-node";branch.open=entry.path.every((u,i)=>u===path[i])||entry.path.length===root.length;
  const b=makeButton(label,()=>go(entry.path));b.className="tree-line";
  summary.append(b);
  if(entry.path.length>root.length){
   const del=document.createElement("button");del.textContent="Delete";del.className="delete-branch";del.setAttribute("aria-label","Delete variation "+label);del.title="Delete this move and unshared descendants";
   del.onclick=event=>{event.preventDefault();event.stopPropagation();requestDelete(entry.path.slice(0,-1),entry.path.at(-1),label)};
   summary.append(del);
  }
  branch.append(summary,children);nodes.set(key,children);
  (nodes.get(parent)||tree).append(branch)
 }
 $("next-gap").disabled=!info.gaps.length;
}
// Pause automatic play after destructive edits, including across reloads,
// so a removed line is not immediately recreated.
function pauseForEdit(){
 $("auto").checked=false;
 try{localStorage.setItem("chesslab-opening-auto-paused","yes")}catch{}
 invalidate();$("last-reply").textContent="";
}
let undoEdit=null;
function saveEdit(nextGraph,nextStudy,nextPath,message){
 // Keep a backup in memory for one undo. Storage failure must be visible.
 const before={graph,study,path:[...path],color:color()};
 const oldGraph=JSON.stringify(graph),oldStudy=JSON.stringify(study);
 try{
  localStorage.setItem(STORAGE,JSON.stringify(nextGraph));
  localStorage.setItem(STUDY_STORAGE,JSON.stringify(nextStudy));
 }catch(e){
  try{localStorage.setItem(STORAGE,oldGraph);localStorage.setItem(STUDY_STORAGE,oldStudy)}catch{}
  notice("Edit could not be saved: "+e.message);return false
 }
 pauseForEdit();undoEdit=before;graph=nextGraph;study=nextStudy;
 $("undo-edit").disabled=false;go(nextPath);notice(message+" Automatic play paused; resume when ready.");return true
}
function requestDelete(parent,u,label){
 const side=color(),g=structuredClone(graph),s=structuredClone(study);
 const result=deleteBranch(g,s,side,parent,u);if(!result){notice("This continuation is not saved.");return}
 if(!confirm("Delete "+label+" from the "+side+" repertoire? This removes the move from all transpositions of the same position and "+(result.removedEdges-1)+" unshared descendant continuation(s). Other reachable branches are retained."))return;
 saveEdit(g,s,parent,"Deleted "+result.removedEdges+" continuation(s).");
}
function requestReset(scope){
 const label=scope==="both"?"both White and Black":scope;
 if(!confirm("Reset "+label+" repertoire? All saved lines and prepared markers in this scope will be removed. Installed knowledge packs and analysis caches are retained. Export a backup first if needed."))return;
 const g=structuredClone(graph),s=structuredClone(study);resetRepertoire(g,s,scope);
 saveEdit(g,s,root,"Reset "+label+" repertoire.");
}
$("reset-current").onclick=()=>requestReset(color());
$("reset-both").onclick=()=>requestReset("both");
$("undo-edit").onclick=()=>{
 if(!undoEdit)return;
 const previous=undoEdit;
 // Undo is available only until a subsequent repertoire edit.
 if(saveEdit(previous.graph,previous.study,previous.path,"Restored previous repertoire.")){
  undoEdit=null;$("undo-edit").disabled=true;
  $("color").value=previous.color;go(previous.path);notice("Previous repertoire restored. Automatic play paused.")
 }
};
function clearUndo(){undoEdit=null;$("undo-edit").disabled=true}
function click(sq){
 if(atHorizon()||pending.length||game.isGameOver())return;
 const piece=game.get(sq);
 if(piece?.color===game.turn()){selected=selected===sq?"":sq;render();return}
 const options=[...legal(game)].filter(([,m])=>m.from===selected&&m.to===sq);
 if(options.length===1)choose(options[0][0]);else if(options.length>1){pending=options.map(([u])=>u);$("promote").hidden=false}else notice("Choose a legal highlighted destination.");
}
function dataName(){return db?.source||"Masters"}
function renderRows(){
 const target=$("recommendations");target.replaceChildren();
 // Opponent candidates are internal only, even during manual analysis or a partial provider response.
 const show=ownerTurn()&&!atHorizon()&&!game.isGameOver();
 $("recommendation-heading").textContent=show?"Choose your move":atHorizon()||game.isGameOver()?"Repertoire endpoint":"Opponent's turn";
 $("recommendation-help").hidden=!show;target.hidden=!show;
 if(!show)return;
 for(const row of rows){
  const a=document.createElement("article"),label=document.createElement("strong");
  a.className="move-option";label.className="move-name";label.textContent=row.san;
  const ranks=document.createElement("span");ranks.className="move-ranks";
  ranks.textContent=[row.engineRank?"Engine #"+row.engineRank:"",row.mastersRank?dataName()+" #"+row.mastersRank:""].filter(Boolean).join(" · ");
  const heading=document.createElement("div");heading.className="move-heading";heading.append(label,ranks);
  const evaluation=document.createElement("div");evaluation.className="move-eval";
  const v=row.evaluation;const value=document.createElement("strong");
  value.textContent=v?(v.kind==="mate"?"Mate "+v.whiteValue:(v.whiteValue>0?"+":"")+(v.whiteValue/100).toFixed(2)):"—";
  const meta=document.createElement("span");meta.textContent=v?(v.pack?"Pack · ":"White · ")+"depth "+v.depth:(controller?"Engine pending":"Engine unavailable");if(v)meta.title=v.version;
  evaluation.append(value,meta);
  const stats=document.createElement("div");stats.className="move-stats";
  const freq=document.createElement("strong");
  freq.textContent=row.database&&db?.total?(100*row.database.games/db.total).toFixed(2)+"%":"—";
  const detail=document.createElement("span");
  detail.textContent=row.database?row.database.games.toLocaleString()+" games · W/D/L "+row.database.white+"/"+row.database.draws+"/"+row.database.black:(controller&&!db?"Masters pending":"Masters unavailable");
  stats.append(freq,detail);
  const button=makeButton("Choose "+row.san,()=>choose(row.uci));button.className="move-select";
  a.append(heading,evaluation,stats,button);target.append(a)
 }
}
async function run(custom=null,{autoPlay=false}={}){
 if(atHorizon()||game.isGameOver()){notice(atHorizon()?"15-move repertoire horizon reached":"Game over");return}
 invalidate();const at=epoch,p=[...path],g=game,depth=+$("depth").value,side=color();
 const c=new AbortController();controller=c;const opts={depth,signal:c.signal};
 const cached=custom?null:lookupPack(p,depth),localStats=cached?.broadcast&&$("local-broadcast").checked?cached.broadcast:null;
 if(autoPlay&&!ownerTurn()&&cached&&localStats){
  db=localStats;rows=combine(g,cached.engine,db);completeUnion=true;providersSettled=true;controller=null;
  clearUndo();study[color()].known[identity(game)]=rows.map(({uci,engineRank,mastersRank})=>({uci,engineRank,mastersRank}));saveStudy();
  playOpponent();return;
 }
 $("sources").textContent=ownerTurn()?"Engine and Masters loading…":"Selecting opponent reply…";notice("");
 if(custom){try{const v=await analyze(p,{...opts,restrict:[custom]});if(epoch===at&&v.length)notice("Custom "+legal(g).get(custom).san+": "+v[0].kind+" "+v[0].whiteValue+" (White perspective, centipawns or mate), depth "+v[0].depth)}catch(e){if(epoch===at)notice(e.message)}finally{if(epoch===at){controller=null;$("sources").textContent="Custom evaluation completed or stopped; analyse for recommendations."}}return}
 // Show completed providers independently; automatic replies require the full union.
 let er=null,mr=null;
 const status=()=> "Engine: "+(!er?"loading…":er.status==="fulfilled"?er.value.length+" moves"+(cached?" (precomputed)":""):"unavailable — "+er.reason.message)+" · "+(localStats?"Broadcast 2200+":"Masters")+": "+(!mr?"loading…":mr.status==="fulfilled"?mr.value.total+" games":"unavailable — "+mr.reason.message);
 const publish=()=>{
  if(epoch!==at)return;
  const eng=er?.status==="fulfilled"?er.value:[];db=mr?.status==="fulfilled"?mr.value:null;
  rows=combine(g,eng,db);
  completeUnion=er?.status==="fulfilled"&&mr?.status==="fulfilled";
  $("sources").textContent=status()+(er&&mr?"":" · partial results");
  if(ownerTurn())renderRows();
 };
 const settle=(promise,fn)=>promise.then(value=>{fn({status:"fulfilled",value})},reason=>{fn({status:"rejected",reason})});
 // Bound the opponent's database wait (including queue time). The owner's
 // statistics can take longer; they never prevent legal move selection.
 const dbAbort=new AbortController(),abortDb=()=>dbAbort.abort();
 c.signal.addEventListener("abort",abortDb,{once:true});
 const dbBudget=autoPlay?2200:20000;
 let timer;
 const dbRequest=Promise.race([
  localStats?Promise.resolve(localStats):masters(p,{signal:dbAbort.signal,token:$("token").value.trim()}),
  new Promise((_,reject)=>{timer=setTimeout(()=>{reject(Error("Masters lookup exceeded "+(dbBudget/1000)+" s"));dbAbort.abort()},dbBudget)})
 ]).finally(()=>{clearTimeout(timer);c.signal.removeEventListener("abort",abortDb)});
 await Promise.all([settle(cached?Promise.resolve(cached.engine):analyze(p,opts),v=>{er=v;publish()}),settle(dbRequest,v=>{mr=v;publish()})]);
 if(epoch!==at)return;
 providersSettled=true;
 const eng=er.status==="fulfilled"?er.value:[],summary=status();
 if(completeUnion&&!ownerTurn()){
  study[color()].known[identity(game)]=rows.map(({uci,engineRank,mastersRank})=>({uci,engineRank,mastersRank}));saveStudy();scheduleTree()
 }
 // Opponent selection uses source ranks, never cross-evaluation: do not block on it.
 if(!ownerTurn()){
  controller=null;
  if(autoPlay&&side===color())playOpponent();
  return
 }
 // On the owner's turn the choices are already clickable; fill optional scores asynchronously.
 const missing=rows.filter(x=>!x.evaluation).map(x=>x.uci);
 if(missing.length&&er.status==="fulfilled"){
  $("sources").textContent=summary+" · cross-evaluating Masters-only moves…";
  try{const x=await analyze(p,{...opts,restrict:missing});if(epoch!==at)return;rows=combine(g,eng,db,x);$("sources").textContent=summary+" · cross-evaluation complete"}
  catch(e){if(epoch===at)$("sources").textContent=summary+" · cross-evaluation unavailable: "+e.message}
 }
 if(epoch===at){controller=null;renderRows();schedulePrefetch()}
}
// Only one low-priority local engine search at a time, never speculative external API calls.
function schedulePrefetch(){
 if(path.length+1>=MAX_REPERTOIRE_PLY||!automatic()||!ownerTurn()||!rows.length||game.isGameOver()||document.hidden||!$("prefetch").checked)return;
 const at=epoch,p=[...path],depth=+$("depth").value;
 const next=rows.find(r=>r.engineRank===1)||rows[0];
 prefetchTimer=setTimeout(async()=>{
  if(epoch!==at||controller||document.hidden||!$("prefetch").checked||lookupPack([...p,next.uci],depth))return;
  const c=new AbortController();prefetchController=c;
  try{await analyze([...p,next.uci],{depth,signal:c.signal,timeout:2500})}catch{}finally{if(prefetchController===c)prefetchController=null}
 },350);
}


function playOpponent(){
 if(atHorizon()||ownerTurn()||game.isGameOver())return;
 if(!providersSettled&&!completeUnion){if(!controller)run(null,{autoPlay:true});return}
 const mode=$("opponent-mode").value;
 let row=opponentMove(game,graph,color(),rows,mode,excluded);
 if(!row&&!completeUnion)row=opponentMove(game,graph,color(),rows,"explore",excluded);
 if(!row){notice("No available legal recommended reply. Retry analysis or manually override.");return}
 const provenance=completeUnion?(db?.source?"Engine + Broadcast 2200+ union":"Engine + Masters union"):row.engineRank?"Engine-only fallback — Masters unavailable":"Masters-only fallback — engine unavailable";
 choose(row.uci,{computer:true,provenance})
}
$("pilot").onclick=()=>{root=[...PILOT];go(root,{follow:true})};
$("start").onclick=()=>{root=[];go(root,{follow:true})};
$("back").onclick=()=>go(path.slice(0,-1));
$("color").onchange=()=>go(root,{follow:true});
$("auto").onchange=()=>{if(automatic()){clearUndo();try{localStorage.removeItem("chesslab-opening-auto-paused")}catch{}}invalidate();render();if(automatic()&&!atHorizon()&&!game.isGameOver()&&!marked(study,color(),path))run(null,{autoPlay:!ownerTurn()})};
$("opponent-play").onclick=()=>playOpponent();
$("another").onclick=()=>{const prev=lastOpponent();if(!prev||!withinHorizon(prev.parent))return;go(prev.parent,{skip:[prev.move]});run(null,{autoPlay:true})};
$("mark").onclick=()=>{clearUndo();invalidate();togglePrepared(study,color(),path);saveStudy();render();notice(marked(study,color(),path)?"Variation endpoint marked prepared.":"Prepared marker removed.")};
$("next-gap").onclick=()=>{const gap=walkRepertoire(graph,study,color(),root).gaps[0];if(!gap)return;if(gap.kind==="reply"){go(gap.path.slice(0,-1));choose(gap.path.at(-1),{computer:true})}else go(gap.path,{follow:true})};
$("analyze").onclick=()=>run();$("cancel").onclick=()=>{invalidate();notice("Analysis cancelled.")};
$("add").onclick=()=>{try{choose(readCustom())}catch(e){notice(e.message)}};
$("eval-custom").onclick=()=>{try{run(readCustom())}catch(e){notice(e.message)}};
$("promote-go").onclick=()=>{const u=pending.find(u=>u.endsWith($("piece").value));if(u)choose(u)};
$("promote-cancel").onclick=()=>{$("promote").hidden=true;pending=[]};
$("export").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({...graph,study,studyRoot:root},null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="chesslab-repertoire.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
$("import").onchange=async()=>{try{const f=$("import").files[0];if(!f)return;if(f.size>5_000_000)throw Error("File exceeds pilot limit");const raw=await f.text(),next=loadGraph(raw),data=JSON.parse(raw),nextStudy=loadStudy(data.study?JSON.stringify(data.study):null);if(!confirm("Replace both local repertoires with this file?"))return;clearUndo();invalidate();graph=next;study=nextStudy;persist();saveStudy();render()}catch(e){notice(e.message)}finally{$("import").value=""}};
// The official pack is a same-origin, independently verified release. Never
// install incomplete downloads, and leave manually installed packs untouched on failure.
$("pack-download").onclick=async()=>{
 const button=$("pack-download");button.disabled=true;
 try{
  $("pack-status").textContent="Downloading verified Three Knights pack…";
  const manifestResponse=await fetch("./packs/manifest.json",{cache:"no-cache",signal:AbortSignal.timeout(15000)});
  if(!manifestResponse.ok)throw Error("Official pack not yet available; live analysis remains available");
  const m=await manifestResponse.json();
  if(m.schema!==1||m.file!=="three-knights-1000.json"||m.count!==1000||m.depth!==24||m.sha256!=="fdfd2162170bb1937327dcfaff0dfede39cad3ca174113937f384f1b6d825855"||!Number.isSafeInteger(m.bytes)||m.bytes<1||m.bytes>25_000_000)throw Error("Unrecognised release manifest");
  const response=await fetch("./packs/"+m.file,{signal:AbortSignal.timeout(30000)});
  if(!response.ok)throw Error("Pack download failed");
  const bytes=await response.arrayBuffer();
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
  if(bytes.byteLength!==m.bytes||hash!==m.sha256)throw Error("Pack checksum mismatch");
  $("pack-status").textContent="Validating all positions and variations…";
  await new Promise(resolve=>setTimeout(resolve,0));
  const data=await installPack(JSON.parse(new TextDecoder().decode(bytes)));
  $("pack-status").textContent=data.count+" validated positions · depth "+data.depth+(data.persisted?" · saved locally":" · session only");
 }catch(e){$("pack-status").textContent=e.message}finally{button.disabled=false}
};
$("pack-import").onchange=async()=>{
 try{const f=$("pack-import").files[0];if(!f)return;if(f.size>25_000_000)throw Error("Pack exceeds 25 MB limit");
 const data=await installPack(JSON.parse(await f.text()));
 $("pack-status").textContent=data.count+" validated positions · depth "+data.depth+(data.persisted?" · saved locally":" · session only");
 }catch(e){$("pack-status").textContent=e.message}finally{$("pack-import").value=""}
};
$("local-broadcast").checked=false;
try{$("local-broadcast").checked=localStorage.getItem("chesslab-use-broadcast")==="yes"}catch{}
$("local-broadcast").onchange=()=>{try{localStorage.setItem("chesslab-use-broadcast",$("local-broadcast").checked?"yes":"no")}catch{}};
let paused=false;try{paused=localStorage.getItem("chesslab-opening-auto-paused")==="yes"}catch{}
$("auto").checked=!paused&&!new URLSearchParams(location.search).has("manual");render();
const startupEpoch=epoch;
restorePack().then(data=>{if(data)$("pack-status").textContent=data.count+" validated positions · depth "+data.depth+" · saved locally";if(epoch===startupEpoch&&automatic()&&!atHorizon()&&!game.isGameOver())run(null,{autoPlay:!ownerTurn()})});

