import {readCourses,changeCourses,locate,flatten,allVariations,courseGraph,saveVariation,notation} from "./repertoire-courses.mjs";
import {rootPath,rootId,rootLabel,opening} from "./opening-roots.mjs";
import {PILOT,MAX_REPERTOIRE_PLY,withinHorizon,STORAGE,makeGame,play,legal,identity,uci,emptyGraph,loadGraph,addEdge,removeEdge,deleteBranch,resetRepertoire,combine,opponentMove,STUDY_STORAGE,emptyStudy,loadStudy,marked,togglePrepared,walkRepertoire,walkRepertoireAsync} from "./model.mjs?v=courses1";
import {analyze,masters} from "./sources.mjs?v=multi14";
import {lookupPack,installPack,installOfficialPack,restorePack,OFFICIAL_RELEASES} from "./knowledge-pack.mjs?v=pack11";
import {DATABASES,LOCAL_IDS,settings,PREF_KEY,union,classic,localIndex,localInfo,installIndex,installOfficialElite,restoreIndexes} from "./multi-db.mjs?v=compact1";
import {importRepertoirePGN,exportRepertoirePGN,coverageMetrics} from "./interchange.mjs?v=3";
import {attachBoardDrag} from "./board-input.mjs?v=2";
import {scanCoverage,LOOKUP_BUDGET} from "./coverage-planner.mjs?v=1";
const $=id=>document.getElementById(id);
const requested=new URLSearchParams(location.search),initialRoot=requested.get("root")==="start"||opening(requested.get("root"))?requested.get("root"):"pilot";
let courseContext=null,editing=null;const standalone=requested.has("draft")||requested.has("unassigned");
if(requested.has("course")){try{const course=locate(readCourses(),requested.get("course"));courseContext=course;editing=flatten(course).find(x=>x.v.id===requested.get("variation"))||null;if(requested.has("variation")&&!editing)throw Error("Variation not found")}catch(e){alert(e.message);location.replace("./");throw e}}
if(requested.has("unassigned")){editing=allVariations(readCourses()).find(x=>x.inbox&&x.v.id===requested.get("unassigned"))||null;if(!editing)throw Error("Unassigned variation not found")}
let path=editing?[...editing.v.path]:rootPath(initialRoot),game=makeGame(path),graph=emptyGraph(),selected="",pending=[],epoch=0,controller=null,rows=[],db=null;
try{graph=loadGraph(localStorage.getItem(STORAGE))}catch(e){$("notice").textContent="Saved repertoire could not be loaded: "+e.message}
let study=emptyStudy(),root=editing?[]:rootPath(initialRoot),excluded=[],completeUnion=false,providersSettled=false;
let prefetchTimer=null,prefetchController=null,treeTimer=null,treeAbort=null;
let packAvailable=false;
const replyCache=new Map();let replyGeneration=0;
function clearReplyCache(){replyCache.clear();replyGeneration++}
function replyKey(p){return JSON.stringify([p,prefs.mode,prefs.ids,+$("depth").value,replyGeneration])}
function fastReplies(){return $("reply-speed").value==="fast"}
function afterPaint(fn){let done=false;const run=()=>{if(done)return;done=true;fn()};requestAnimationFrame(()=>setTimeout(run,0));setTimeout(run,50)}
let coverageController=null,coverageResult=null;
const coverageMasters=new Map();
let autoReplyPending=false;
const creator=!!courseContext||standalone;
const defaultProviders=()=>creator?{mode:"hybrid",ids:["masters"],verify:true}:settings(null);
let prefs=defaultProviders(),providerRows=new Map(),providerStatus=new Map(),engineRows=[],scoreRows=[],selectionLabel="";
try{const saved=localStorage.getItem(PREF_KEY);if(saved!==null)prefs=settings(saved)}catch{}
try{study=loadStudy(localStorage.getItem(STUDY_STORAGE))}catch(e){$("notice").textContent="Study metadata not loaded: "+e.message}
if(courseContext){({graph,study}=courseGraph(courseContext))}
function atHorizon(){return false}
function ownerTurn(){return game.turn()===(color()==="white"?"w":"b")}
function automatic(){return $("auto").checked}
const AUTO_ANALYSIS_KEY="chesslab-opening-auto-analysis-v1";
function autoAnalyse(){return !!$("auto-analyse")?.checked}
function schedulePositionAnalysis(follow=false){
 const reply=follow&&automatic()&&!marked(study,color(),path);
 if((autoAnalyse()||reply)&&!atHorizon()&&!game.isGameOver()){const at=epoch;afterPaint(()=>{if(epoch===at&&!controller&&(autoAnalyse()||reply&&automatic()))run(null,{autoPlay:reply&&automatic()&&!ownerTurn()})})}
}
function saveStudy(){if(courseContext||standalone)return true;try{localStorage.setItem(STUDY_STORAGE,JSON.stringify(study));return true}catch(e){notice("Study metadata not saved: "+e.message);return false}}
function color(){return $("color").value}
function notice(t){$("notice").textContent=t}
function persist(){if(courseContext||standalone)return true;try{localStorage.setItem(STORAGE,JSON.stringify(graph));return true}catch(e){notice("Repertoire not saved: "+e.message);return false}}
function invalidate(){autoReplyPending=false;clearCoveragePlan();clearTimeout(prefetchTimer);prefetchController?.abort();prefetchController=null;epoch++;controller?.abort();controller=null;rows=[];db=null;providerRows=new Map();providerStatus=new Map();engineRows=[];scoreRows=[];selectionLabel="";completeUnion=false;providersSettled=false;$("sources").textContent="Select Analyse for this position.";$("source-summary").textContent="Source status";clearSuggestions();$("promote").hidden=true;pending=[]}
function go(p,{follow=false,skip=[],nextGame=null}={}){invalidate();path=[...p];game=nextGame||makeGame(path);selected="";excluded=skip;render();schedulePositionAnalysis(follow)}
function choose(u,{computer=false,follow=true,provenance=""}={}){try{if(game.isGameOver())throw Error("Game over — go back to continue");const m=legal(game).get(u);if(!m)throw Error("Illegal move");clearUndo();addEdge(graph,color(),game,u);const san=m.san;play(game,u);go([...path,u],{follow,nextGame:game});const saved=persist();if(saved)notice((computer?"Opponent played "+san+". ":"")+(courseContext||standalone?"Draft move — save variation to retain this line.":"Exploration continuation saved (not a named variation)."));if(computer)$("last-reply").textContent="Opponent played "+san+(provenance?" · "+provenance:"")+"."}catch(e){notice(e.message)}}
function readCustom(){let s=$("custom").value.trim();if(legal(game).has(s))return s;const g=makeGame(path),m=g.move(s,{strict:true});return uci(m)}
function makeButton(t,fn){let b=document.createElement("button");b.textContent=t;b.onclick=fn;return b}
function render({boardOnly=false}={}){
 const board=$("board");const end=atHorizon(),over=game.isGameOver(),targets=end||!selected?[]:[...legal(game).values()].filter(m=>m.from===selected).map(m=>m.to);
 const black=color()==="black";board.dataset.orientation=black?"black":"white";
 for(let idx=0;idx<64;idx++){
  const row=Math.floor(idx/8),col=idx%8,r=black?row+1:8-row,f=black?7-col:col;
  const sq="abcdefgh"[f]+r,p=game.get(sq);
  let b=board.children[idx];
  if(!b){b=makeButton("",()=>click(b.dataset.square));board.append(b)}
  if(b.dataset.square!==sq)b.dataset.square=sq;
  let coord=b.querySelector("small");
  if(row===7||col===0){if(!coord){coord=document.createElement("small");b.append(coord)}if(coord.textContent!==sq)coord.textContent=sq}
  else coord?.remove();
  const last=path.at(-1)||"";
  const cls=((8-r+f)%2?"dark":"light")+(sq===selected?" selected":"")+(targets.includes(sq)?" target":"")+(last&&(last.slice(0,2)===sq||last.slice(2,4)===sq)?" last-move":"");
  if(b.className!==cls)b.className=cls;if(b.disabled!==end)b.disabled=end;const label=sq+(p?" "+p.color+" "+p.type:" empty");if(b.getAttribute("aria-label")!==label)b.setAttribute("aria-label",label);
  let img=b.querySelector("img");
  if(p){const src=ChessLabAppearance.piece(p.color+p.type.toUpperCase(),"../v02/pieces/"+p.color+p.type.toUpperCase()+".svg");
   if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.prepend(img)}
   if(img.getAttribute("src")!==src)img.setAttribute("src",src)
  }else if(img)img.remove();
 }
 if(boardOnly)return;
 $("turn").textContent=(game.turn()==="w"?"White":"Black")+" to move"+(game.isCheck()?" · Check":"")+(over?" · Game over":"");
 $("history").textContent=game.history().map((s,i)=>(i%2===0?Math.floor(i/2)+1+". ":"")+s).join(" ");
 $("fen").textContent=game.fen();$("back").disabled=path.length<=root.length;
 const saved=$("saved");saved.replaceChildren();
 for(const e of graph[color()][identity(game)]||[]){const line=document.createElement("div");line.append(makeButton(e.san,()=>go([...path,e.uci])),makeButton("Remove "+e.san,()=>requestDelete([...path],e.uci,e.san)));saved.append(line)}
 $("stats").textContent=Object.keys(graph[color()]).length+" saved positions · "+Object.values(graph[color()]).flat().length+" continuations";
 $("analyze").disabled=end||over;if($("analyze-position"))$("analyze-position").disabled=end||over;$("opponent-play").disabled=end||ownerTurn()||over;$("add").disabled=end||over;$("eval-custom").disabled=end||over;$("horizon").textContent=path.length+" plies";
 $("role").textContent=ownerTurn()?"Your turn — choose a repertoire move.":automatic()?"Opponent's turn — ChessLab selects a reply, or you may override.":"Opponent's turn — choose a reply or play it manually.";
 $("mark").textContent=marked(study,color(),path)?"Unmark prepared endpoint":"Mark variation prepared";
 $("another").disabled=!lastOpponent()||!withinHorizon(lastOpponent().parent);
 updateWorkspace();scheduleTree();renderRows();
}
function lastOpponent(){
 for(let i=path.length-1;i>=root.length;i--)if((i%2===0?"white":"black")!==color())return {parent:path.slice(0,i),move:path[i]};
 return null;
}
// Coalesce secondary tree work after interactive board updates; next-gap
// recomputes synchronously when explicitly requested, so stale display cannot choose a stale gap.
function scheduleTree(){
 clearTimeout(treeTimer);treeAbort?.abort();
 $("coverage").textContent="Updating preparation coverage…";
 $("next-gap").disabled=true;
 treeTimer=setTimeout(async()=>{treeTimer=null;const c=new AbortController();treeAbort=c;const side=color(),scope=root.slice();const info=await walkRepertoireAsync(graph,study,side,scope,{signal:c.signal});if(!info||c.signal.aborted||treeAbort!==c)return;renderTree(info)},180);
}
function renderTree(info){
 const tree=$("tree");
 const openPaths=new Set([...tree.querySelectorAll("details[open]")].map(n=>n.dataset.path));const scroll=tree.scrollTop;
 tree.replaceChildren();
 const c=coverageMetrics(graph,study,color(),root,{report:info});
 $("coverage").textContent=(c.observedReplies?c.savedReplies+"/"+c.observedReplies+" observed opponent replies saved":"No observed-reply denominator")+" · "+c.unknown+" unknown opponent positions · "+c.ownerGaps+" owner gaps · "+c.markedEndpoints+" reachable marked endpoints"+(c.truncated?" · traversal capped":"")+" (sampled, not exhaustive)";
 const n=c.observedReplies?Math.round(100*c.savedReplies/c.observedReplies):null;
 $("workspace-coverage-value").textContent=n===null?"—":n+"%";$("workspace-progress").hidden=n===null;$("workspace-progress").value=n??0;
 $("workspace-coverage-note").textContent=(n===null?"No observed replies":c.savedReplies+"/"+c.observedReplies+" observed replies saved")+" · "+c.unknown+" unknown · "+c.ownerGaps+" owner gaps"+(c.truncated?" · capped scan":"");
 if(!$("tree").closest("details").open){tree.dataset.dirty="1";$("next-gap").disabled=!info.gaps.length;return}
 delete tree.dataset.dirty;const visible=info.lines.slice(0,100),nodes=new Map();
 for(const entry of visible){
  const key=entry.path.join(" "),parent=entry.path.slice(0,-1).join(" "),last=entry.san.split(" ").at(-1)||"Starting position";
  const label=(entry.prepared?"✓ ":"")+(entry.path.length===root.length?(entry.san||"Starting position"):Math.ceil(entry.path.length/2)+(entry.path.length%2?". ":"... ")+last)+(entry.bounded?" · horizon":"");
  const branch=document.createElement("details"),summary=document.createElement("summary"),children=document.createElement("div");
  branch.className="variation-node";branch.dataset.path=key;branch.open=openPaths.has(key)||entry.path.every((u,i)=>u===path[i])||entry.path.length===root.length;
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
 tree.scrollTop=scroll;$("next-gap").disabled=!info.gaps.length;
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
  if(!courseContext&&!standalone){localStorage.setItem(STORAGE,JSON.stringify(nextGraph));
  localStorage.setItem(STUDY_STORAGE,JSON.stringify(nextStudy));}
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
 if(piece?.color===game.turn()){selected=selected===sq?"":sq;render({boardOnly:true});return}
 const options=[...legal(game)].filter(([,m])=>m.from===selected&&m.to===sq);
 if(options.length===1)choose(options[0][0]);else if(options.length>1){pending=options.map(([u])=>u);$("promote").hidden=false}else notice("Choose a legal highlighted destination.");
}
let suggestionEpoch=-1,groupNodes=new Map();
function clearSuggestions(){
 const target=$("recommendations");target.replaceChildren();groupNodes.clear();suggestionEpoch=-1;
 $("suggestion-empty").hidden=false;$("suggestion-empty").textContent="Updating position…";
}
function renderRows(){
 const target=$("recommendations"),placeholder=$("suggestion-empty");
 const show=!atHorizon()&&!game.isGameOver()&&(ownerTurn()||!autoReplyPending);
 $("recommendation-heading").textContent=atHorizon()||game.isGameOver()?"Repertoire endpoint":ownerTurn()?"Choose your move":autoReplyPending?"Opponent's turn":"Choose opponent reply";
  $("recommendation-help").hidden=!show;target.hidden=!show;
 if(!show){if(target.childElementCount)clearSuggestions();placeholder.hidden=false;placeholder.textContent=atHorizon()||game.isGameOver()?"End of variation.":"Selecting opponent reply…";return}
 if(suggestionEpoch!==epoch){groupNodes.clear();target.replaceChildren();suggestionEpoch=epoch}
 placeholder.hidden=rows.length>0;
 placeholder.textContent=controller?"Finding moves for this position…":providersSettled?"No recommendations from the available sources.":autoAnalyse()?"Waiting for current-position analysis…":"Analyse this position to see suggestions.";
 const active=new Set();
 const options=new Map(rows.map(row=>[row.uci,row]));
 function group(id,name,items,source=null,status=""){
  if(!items.length)return;active.add(id);
  const signature=JSON.stringify([name,status,items.map(m=>[m,options.get(m.uci)?.evaluation]),prefs.mode]);
  const previous=groupNodes.get(id);
  if(previous?.signature===signature)return;
  const section=document.createElement("section"),heading=document.createElement("h3");section.className="database-group";section.dataset.source=id;heading.textContent=name;section.append(heading);heading.className="compact-source-heading";const details=document.createElement("span");details.className="compact-source-meta";details.textContent=id==="engine"?"White perspective"+(items.every(m=>m.depth===items[0].depth)?" · depth "+items[0].depth:"") :status;heading.append(details);if(id!=="engine"){const key=document.createElement("p");key.className="compact-column-key";key.textContent="Move · games · White / Draw / Black · eval (White)";section.append(key)}
  const renderedAt=epoch;

  for(const [i,m] of items.entries()){
   const row=options.get(m.uci);if(!row)continue;
   const a=document.createElement("article"),label=document.createElement("strong");a.className="move-option";a.dataset.uci=row.uci;label.className="move-name";label.textContent=row.san;
   const ranks=document.createElement("span");ranks.className="move-ranks";ranks.textContent="#"+(i+1);
   const title=makeButton("",()=>{if(epoch===renderedAt&&!autoReplyPending&&rows.some(x=>x.uci===row.uci))choose(row.uci)});title.className="move-heading move-select";title.setAttribute("aria-label","Choose "+row.san);title.append(label,ranks);
   const evaluation=document.createElement("div");evaluation.className="move-eval";const v=row.evaluation,value=document.createElement("strong"),meta=document.createElement("span");
   value.textContent=v?(v.kind==="mate"?"Mate "+v.whiteValue:(v.whiteValue>0?"+":"")+(v.whiteValue/100).toFixed(2)):"—";
   meta.textContent=v?(v.pack?"Pack · ":"")+"d"+v.depth:"—";if(v)meta.title=(v.version||"Stockfish")+" · White perspective · depth "+v.depth;
   if(prefs.mode==="safeguard"&&v){
    // Flag a materially worse scored move without suppressing a database candidate.
    const sign=game.turn()==="w"?1:-1,scored=rows.map(x=>x.evaluation).filter(x=>x&&x.kind==="cp");
    const best=Math.max(...scored.map(x=>sign*x.whiteValue));
    const losingMate=v.kind==="mate"&&sign*v.whiteValue<0;
    if(losingMate||(v.kind==="cp"&&best-sign*v.whiteValue>=150)){meta.textContent+=" · tactical caution";meta.className="tactical-caution"}
   }
   evaluation.append(value,meta);
   const stats=document.createElement("div");stats.className="move-stats";
   if(source){
    const count=document.createElement("div");count.className="compact-count";const freq=document.createElement("span"),detail=document.createElement("span");
    freq.textContent=source.total?(100*m.games/source.total).toFixed(1)+"%":"—";detail.textContent=m.games.toLocaleString();detail.title=m.games.toLocaleString()+" games";count.append(freq,detail);stats.append(count);
    const wdl=document.createElement("div");wdl.className="move-wdl compact-wdl";wdl.setAttribute("role","img");
    wdl.setAttribute("aria-label","White "+m.white+" wins, "+m.draws+" draws, Black "+m.black+" wins");
    wdl.title="White / Draw / Black: "+m.white+" / "+m.draws+" / "+m.black;
    for(const [k,n] of [["white",m.white],["draw",m.draws],["black",m.black]]){if(!n)continue;const part=document.createElement("span"),pct=100*n/m.games;part.className="wdl-"+k;part.style.flexGrow=String(n);part.textContent=pct>=19?Math.round(pct)+"%":"";wdl.append(part)}
    stats.append(wdl)
   }else{
    const pv=document.createElement("span");pv.className="compact-pv";const line=Array.isArray(v?.sanPV)?v.sanPV.slice(1).join(" "):"";pv.textContent=line;pv.title=line;stats.append(pv)
   }
   a.append(title,stats,evaluation);section.append(a)
  }
  if(previous){
   // When only scores change, retain the actual move buttons and their focus.
   const before=[...previous.node.querySelectorAll("article")],after=[...section.querySelectorAll("article")];
   if(before.length===after.length&&before.every((n,i)=>n.dataset.uci===after[i].dataset.uci)){
    for(let i=0;i<before.length;i++){
     for(const cls of [".move-eval",".move-stats"]){
      const old=before[i].querySelector(cls),fresh=after[i].querySelector(cls);
      if(old.outerHTML!==fresh.outerHTML)old.replaceWith(fresh)
     }
    }
    const oldHeading=previous.node.querySelector("h3"),newHeading=section.querySelector("h3");if(oldHeading.outerHTML!==newHeading.outerHTML)oldHeading.replaceWith(newHeading);
    groupNodes.set(id,{node:previous.node,signature});return
   }
   previous.node.replaceWith(section)
  }else{section.classList.add("suggestion-enter");if(document.querySelector(".studio-fixed")&&!["engine","masters"].includes(id)){let extra=target.querySelector(".studio-extra-sources");if(!extra){extra=document.createElement("div");extra.className="studio-extra-sources";extra.setAttribute("aria-label","Additional game databases");target.append(extra)}extra.append(section)}else target.append(section)}
  groupNodes.set(id,{node:section,signature})
 }
 if(prefs.mode==="hybrid"||prefs.mode==="engine")group("engine","Stockfish",engineRows.slice(0,3),null,engineRows.length?"":providerStatus.get("engine")||"Not analysed");
 if(prefs.mode!=="engine")for(const d of DATABASES.filter(d=>prefs.ids.includes(d.id))){
  const data=providerRows.get(d.id);group(d.id,d.name,data?.top||[],data,data?data.total+" games"+(data.top.length?"":" · no continuations"):providerStatus.get(d.id)||"Not queried");
 }
 for(const [id,entry] of groupNodes)if(!active.has(id)){entry.node.remove();groupNodes.delete(id)}
 const extra=target.querySelector(".studio-extra-sources");if(extra&&!extra.childElementCount)extra.remove();
 // Reorder only if necessary; providers completing at different times should not duplicate rows.
 const order=["engine",...DATABASES.map(d=>d.id)].filter(id=>groupNodes.has(id));
 for(let i=0;i<order.length;i++){const node=groupNodes.get(order[i]).node;if(target.children[i]!==node)target.insertBefore(node,target.children[i]||null)}
}

function rememberCoverageMasters(key,data){
 coverageMasters.delete(key);coverageMasters.set(key,data);
 if(coverageMasters.size>512)coverageMasters.delete(coverageMasters.keys().next().value)
}
function clearCoveragePlan(){
 coverageController?.abort();coverageController=null;coverageResult=null;
 $("coverage-plan-results").replaceChildren();$("coverage-plan-status").textContent="Scan the saved repertoire to find deep gaps.";
 $("coverage-scan").disabled=false;$("coverage-query").disabled=true;$("coverage-stop").disabled=true
}
function coverageSources(p,g){
 const databases=new Map(),key=identity(g),enabled=prefs.mode==="engine"?[]:prefs.ids;
 for(const id of enabled){
  if(id==="masters"){if(coverageMasters.has(key))databases.set(id,coverageMasters.get(key));continue}
  if(id==="broadcast"){const data=lookupPack(p,1)?.broadcast;if(data)databases.set(id,data);continue}
  if(LOCAL_IDS.includes(id)&&localInfo(id)){const data=localIndex(id,g);if(data)databases.set(id,data)}
 }
 return {databases,canQueryMasters:enabled.includes("masters"),mastersQueried:coverageMasters.has(key)}
}
const coverageName=id=>DATABASES.find(d=>d.id===id)?.short||id;
const evidenceText=e=>e.map(x=>coverageName(x.source)+" #"+x.rank+" · "+x.games+"/"+x.total+" games ("+(100*x.games/x.total).toFixed(1)+"%)").join(" | ");
function displayCoverage(report){
 const target=$("coverage-plan-results");target.replaceChildren();
 const summary=document.createElement("p");
 summary.textContent=report.visited+" paths inspected · "+report.gaps.length+" deep gaps · "+report.stopped.prepared+" marked endpoints excluded"+(report.truncated?" · traversal capped; scan a narrower branch":"");
 target.append(summary);
 const table=document.createElement("table");table.className="coverage-depth-table";
 const head=document.createElement("tr");for(const label of ["Move","Evidence / positions","Replies saved / observed","Owner gaps","Unknown opponent"]){const th=document.createElement("th");th.scope="col";th.textContent=label;head.append(th)}table.append(head);
 for(const d of report.depths){const tr=document.createElement("tr");for(const value of [d.move,d.withEvidence+"/"+d.positions,d.savedReplies+"/"+d.observedReplies,d.ownerGaps,d.unknownOpponent]){const td=document.createElement("td");td.textContent=String(value);tr.append(td)}table.append(tr)}
 target.append(table);
 if(!report.depths.length){const p=document.createElement("p");p.textContent="No unmarked reachable positions in this move range. Extend an earlier saved branch, or choose an earlier start move.";target.append(p)}
 for(const gap of report.gaps.slice(0,20)){
  const card=document.createElement("article");card.className="coverage-gap";
  const title=document.createElement("strong");title.textContent="Move "+gap.move+" · "+(gap.kind==="reply"?"Missing opponent "+gap.san:gap.kind==="owner"?"Choose your continuation":"Opponent replies not observed");card.append(title);
  const line=document.createElement("p");line.textContent=makeGame(gap.path).history().join(" ");card.append(line);
  const ev=document.createElement("p");ev.textContent=gap.kind==="reply"?evidenceText(gap.evidence):gap.kind==="owner"&&gap.candidates.length?gap.candidates.map(c=>c.san+": "+evidenceText(c.evidence)).join(" · "):"No database candidates observed in the scanned sources; not proof of no games.";card.append(ev);
  card.append(makeButton("Open position",()=>go(gap.path)));
  if(gap.kind==="reply")card.append(makeButton("Save "+gap.san+" and inspect next position",()=>{go(gap.path);choose(gap.uci,{computer:true,follow:false,provenance:"Coverage planner · "+gap.evidence.map(e=>coverageName(e.source)).join(" + ")})}));
  target.append(card)
 }
 if(report.gaps.length>20){const p=document.createElement("p");p.textContent="Showing first 20 of "+report.gaps.length+" gaps; narrow the scope to inspect other branches.";target.append(p)}
}
async function runCoverage(query=false){
 if(coverageController)return;
 const previous=coverageResult,c=new AbortController(),signal=c.signal;coverageController=c;
 $("coverage-scan").disabled=true;$("coverage-query").disabled=true;$("coverage-stop").disabled=false;
 const side=color(),scope=$("coverage-scope").value==="branch"?path.slice():root.slice(),minMove=+$("coverage-min-move").value;
 const scan=()=>scanCoverage(graph,study,side,scope,coverageSources,{minMove,signal});
 try{
  $("coverage-plan-status").textContent="Scanning enabled local sources and observed Masters replies…";
  let report=query&&previous?previous:await scan();if(signal.aborted)return;
  if(query){
   let completed=0;const batch=report.lookups.slice(0,LOOKUP_BUDGET);
   for(const item of batch){
    if(signal.aborted)return;
    $("coverage-plan-status").textContent="Masters lookup "+(completed+1)+" / "+batch.length+" · move "+item.move;
    try{const data=await masters(item.path,{signal,token:$("token").value.trim()});if(signal.aborted)return;rememberCoverageMasters(item.key,data);completed++}
    catch(e){if(signal.aborted)return;$("coverage-plan-status").textContent="Stopped after "+completed+" successful Masters lookups: "+e.message;report=await scan();if(signal.aborted)return;coverageResult=report;displayCoverage(report);return}
   }
   report=await scan();if(signal.aborted)return;
   $("coverage-plan-status").textContent=completed+" Masters positions queried; "+report.lookups.length+" eligible unqueried positions remain in this scan.";
  }else $("coverage-plan-status").textContent="Scan complete · "+report.lookups.length+" eligible unqueried Masters positions.";
  coverageResult=report;displayCoverage(report)
 }catch(e){if(!signal.aborted)$("coverage-plan-status").textContent=e.message}
 finally{if(coverageController===c){coverageController=null;$("coverage-scan").disabled=false;$("coverage-query").disabled=!coverageResult?.lookups.length;$("coverage-stop").disabled=true}}
}
$("coverage-scan").onclick=()=>runCoverage();
$("coverage-query").onclick=()=>runCoverage(true);
$("coverage-stop").onclick=()=>{coverageController?.abort();coverageController=null;coverageResult=null;$("coverage-plan-status").textContent="Cancelled. Completed Masters results remain available for this session.";$("coverage-scan").disabled=false;$("coverage-query").disabled=true;$("coverage-stop").disabled=true;$("coverage-plan-results").replaceChildren()};
$("coverage-scope").onchange=clearCoveragePlan;$("coverage-min-move").onchange=clearCoveragePlan;

$("tree").closest("details").addEventListener("toggle",()=>{if($("tree").closest("details").open&&$("tree").dataset.dirty)scheduleTree()});
function recordUnion(){
 if(!completeUnion||ownerTurn()||!rows.length)return;
 clearUndo();study[color()].known[identity(game)]=rows.map(({uci,engineRank,mastersRank})=>({uci,engineRank,mastersRank}));saveStudy();scheduleTree()
}
async function run(custom=null,{autoPlay=false}={}){
 if(atHorizon()||game.isGameOver()){notice("Game over");return}
 invalidate();const at=epoch,p=[...path],g=game,depth=+$("depth").value,side=color(),mode=prefs.mode;
 autoReplyPending=autoPlay&&!ownerTurn();const c=new AbortController();controller=c;const opts={depth,signal:c.signal};renderRows();
 if(custom){try{const v=await analyze(p,{...opts,restrict:[custom]});if(epoch===at&&v.length)notice("Custom "+legal(g).get(custom).san+": "+v[0].kind+" "+v[0].whiteValue+" (White perspective), depth "+v[0].depth)}catch(e){if(epoch===at)notice(e.message)}finally{if(epoch===at){controller=null;$("sources").textContent="Custom evaluation completed or stopped.";renderRows()}}return}
 $("source-summary").textContent="Looking up sources…";
 const useEngine=mode==="hybrid"||mode==="engine",ids=mode==="engine"?[]:prefs.ids;
 const key=replyKey(p),memo=autoPlay&&!ownerTurn()?replyCache.get(key):null;
 if(memo){rows=memo.rows;completeUnion=true;providersSettled=true;selectionLabel=memo.label+" · cached";controller=null;recordUnion();playOpponent();return}
 const statisticsPack=lookupPack(p,1),cached=statisticsPack?.engine.every(x=>x.depth>=depth)?statisticsPack:null;
 if(prefs.verify&&cached)scoreRows=cached.engine;
 let failures=0,uninstalled=0;
 const status=()=>[...(useEngine?["Engine: "+(providerStatus.get("engine")||"loading…")]:[]),...DATABASES.filter(d=>ids.includes(d.id)).map(d=>d.short+": "+(providerStatus.get(d.id)||"loading…"))].join(" · ")||"No databases selected.";
 const publish=()=>{
  if(epoch!==at)return;
  rows=union(g,engineRows,providerRows,scoreRows);
  $("sources").textContent=status();$("source-summary").textContent=providerRows.size+" databases ready"+(useEngine&&engineRows.length?" · engine ready":"");
  renderRows()
 };
 // Use local providers synchronously. A missing import is explicitly uninstalled,
 // not a zero-game result from a loaded corpus.
 const remote=[];
 for(const id of ids){
  if((LOCAL_IDS.includes(id)&&(id!=="classic"||localInfo("classic")))||id==="broadcast"){
   const data=id==="broadcast"?statisticsPack?.broadcast:localIndex(id,g);
   if(data){providerRows.set(id,data);providerStatus.set(id,data.total+" games")}
   else{
    const missing=id==="broadcast"?!packAvailable:!localInfo(id);
    providerStatus.set(id,missing?"index not installed":"pack unavailable at position");
    if(missing)uninstalled++;else failures++
   }
  }else remote.push(id);
 }
 if(useEngine&&cached){engineRows=cached.engine;providerStatus.set("engine",engineRows.length+" moves (precomputed)")}
 const bounded=(fn,budget)=>{
  const child=new AbortController(),abort=()=>child.abort();
  c.signal.addEventListener("abort",abort,{once:true});let timer;
  return Promise.race([Promise.resolve().then(()=>fn(child.signal)),new Promise((_,reject)=>{timer=setTimeout(()=>{reject(Error("lookup timed out"));child.abort()},budget)})]).finally(()=>{clearTimeout(timer);c.signal.removeEventListener("abort",abort)})
 };
 const finish=()=>{
  if(epoch!==at)return false;
  providersSettled=true;completeUnion=failures===0;
  rows=union(g,engineRows,providerRows,scoreRows);
  const names=DATABASES.filter(d=>providerRows.has(d.id)&&providerRows.get(d.id).top.length).map(d=>d.short);
  selectionLabel=[...(engineRows.length?["Engine"]:[]),...names].join(" + ")+" union"+(completeUnion?(uninstalled?" — installed sources only":""):" — partial sources");
  // Preserve legacy provenance for single-source hybrid/fallback regression.
  if(engineRows.length&&!names.length&&mode==="hybrid")selectionLabel="Engine-only fallback — Masters unavailable";
  if(!engineRows.length&&names.length&&mode==="hybrid")selectionLabel="Masters-only fallback — engine unavailable";
  controller=null;if(!ownerTurn()&&completeUnion&&rows.length){replyCache.set(key,{rows:rows.map(({uci,engineRank,mastersRank})=>({uci,engineRank,mastersRank})),label:selectionLabel});if(replyCache.size>256)replyCache.delete(replyCache.keys().next().value)}recordUnion();$("sources").textContent=status();$("source-summary").textContent=providerRows.size+" databases ready"+(useEngine&&engineRows.length?" · engine ready":"")+(failures?" · partial":"")+(uninstalled?" · some not installed":"");
  if(!ownerTurn()&&autoPlay&&side===color()){playOpponent();return false}
  autoReplyPending=false;renderRows();return true
 };
 // Opt-in fast replies never record a partial union as complete, and never substitute an engine in Masters-only.
 if(autoPlay&&!ownerTurn()&&fastReplies()&&(remote.length||useEngine&&!cached)){
  const available=union(g,engineRows,providerRows,scoreRows),policy=$("opponent-mode").value;
  const candidate=opponentMove(g,graph,side,available,policy==="engine"&&!useEngine?"explore":policy==="masters"&&mode==="engine"?"explore":policy,excluded);
  if(candidate){controller=null;choose(candidate.uci,{computer:true,provenance:"Fast reply — available local sources (not full union)"});return}
  if(policy==="explore"||policy==="random"){const saved=(graph[side][identity(g)]||[]).find(e=>!excluded.includes(e.uci)&&legal(g).has(e.uci));if(saved){controller=null;choose(saved.uci,{computer:true,provenance:"Fast reply — saved repertoire (not full union)"});return}}
 }
 // Fast path: all requested sources are local; no engine worker/network.
 if(!remote.length&&(!useEngine||cached)){
  if(!finish())return;
 }else{
  publish();
  const tasks=remote.map(id=>bounded(signal=>id==="classic"?classic(p,{signal}):masters(p,{signal,token:$("token").value.trim(),kind:id}),autoPlay?2600:20000).then(data=>{
   if(epoch!==at)return;providerRows.set(id,data);if(id==="masters")rememberCoverageMasters(identity(g),data);providerStatus.set(id,data.total+" games");publish()
  },e=>{if(epoch!==at)return;failures++;providerStatus.set(id,"unavailable — "+e.message);publish()}));
  if(useEngine&&!cached)tasks.push(analyze(p,opts).then(v=>{if(epoch!==at)return;engineRows=v;providerStatus.set("engine",v.length+" moves");publish()},e=>{if(epoch!==at)return;failures++;providerStatus.set("engine","unavailable — "+e.message);publish()}));
  await Promise.all(tasks);if(!finish())return
 }
 // Masters only never starts Stockfish. Safeguard evaluates database moves on
 // the owner's turn without changing the opponent's union or hiding rare moves.
 const missing=rows.filter(x=>!x.evaluation).map(x=>x.uci);
 if((mode==="safeguard"||mode==="hybrid")&&missing.length&&rows.length){
  controller=c;$("sources").textContent=status()+" · cross-evaluating database moves…";
  try{const v=await analyze(p,{...opts,restrict:missing,timeout:20000});if(epoch!==at)return;scoreRows=[...scoreRows,...v];rows=union(g,engineRows,providerRows,scoreRows)}
  catch(e){if(epoch===at)notice("Optional tactical evaluation unavailable: "+e.message)}
  finally{if(epoch===at){controller=null;$("sources").textContent=status();renderRows()}}
 }
 if(epoch===at)schedulePrefetch()
}
// Only one low-priority local engine search at a time, never speculative external API calls.
function schedulePrefetch(){
 if(!["hybrid","engine"].includes(prefs.mode)||path.length+1>=MAX_REPERTOIRE_PLY||!automatic()||!ownerTurn()||!rows.length||game.isGameOver()||document.hidden||!$("prefetch").checked)return;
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
 if(!providersSettled&&!completeUnion){if(!autoReplyPending)run(null,{autoPlay:true});return}
 const mode=$("opponent-mode").value;
 let row=opponentMove(game,graph,color(),rows,mode==="engine"&&!["hybrid","engine"].includes(prefs.mode)?"explore":mode==="masters"&&prefs.mode==="engine"?"explore":mode,excluded);
 if(!row&&!completeUnion)row=opponentMove(game,graph,color(),rows,"explore",excluded);
 if(!row){autoReplyPending=false;renderRows();notice(prefs.mode==="masters"||prefs.mode==="safeguard"?"No available database reply. Choose a legal move manually, enable a database, or switch analysis mode.":"No available legal recommended reply. Retry analysis or manually override.");return}
 const provenance=selectionLabel||"Available recommendation sources";
 choose(row.uci,{computer:true,provenance})
}
$("pilot").onclick=()=>{root=[...PILOT];go(root,{follow:true})};
$("start").onclick=()=>{root=[];go(root,{follow:true})};
$("back").onclick=()=>{if(path.length>root.length)go(path.slice(0,-1))};
$("color").onchange=()=>go(root,{follow:true});
$("auto").onchange=()=>{if(automatic()){clearUndo();try{localStorage.removeItem("chesslab-opening-auto-paused")}catch{}}invalidate();render();schedulePositionAnalysis(true)};
$("auto-analyse").onchange=()=>{try{localStorage.setItem(AUTO_ANALYSIS_KEY,autoAnalyse()?"on":"off")}catch{}invalidate();render();if(autoAnalyse())schedulePositionAnalysis(false)};
$("opponent-play").onclick=()=>playOpponent();
$("another").onclick=()=>{const prev=lastOpponent();if(!prev||!withinHorizon(prev.parent))return;go(prev.parent,{skip:[prev.move]});run(null,{autoPlay:true})};
$("mark").onclick=()=>{clearUndo();invalidate();togglePrepared(study,color(),path);saveStudy();render();notice(marked(study,color(),path)?"Variation endpoint marked prepared.":"Prepared marker removed.")};
$("next-gap").onclick=()=>{const gap=walkRepertoire(graph,study,color(),root).gaps[0];if(!gap)return;if(gap.kind==="reply"){go(gap.path.slice(0,-1));choose(gap.path.at(-1),{computer:true})}else go(gap.path,{follow:true})};
$("analyze").onclick=()=>run();if($("analyze-position"))$("analyze-position").onclick=()=>run();$("cancel").onclick=()=>{invalidate();renderRows();notice("Analysis cancelled.")};
$("add").onclick=()=>{try{choose(readCustom())}catch(e){notice(e.message)}};
$("eval-custom").onclick=()=>{try{run(readCustom())}catch(e){notice(e.message)}};
$("promote-go").onclick=()=>{const u=pending.find(u=>u.endsWith($("piece").value));if(u)choose(u)};
$("promote-cancel").onclick=()=>{$("promote").hidden=true;pending=[]};
$("export").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({...graph,study,studyRoot:root},null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="chesslab-repertoire.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
$("import").onchange=async()=>{try{const f=$("import").files[0];if(!f)return;if(f.size>5_000_000)throw Error("File exceeds pilot limit");const raw=await f.text(),next=loadGraph(raw),data=JSON.parse(raw),nextStudy=loadStudy(data.study?JSON.stringify(data.study):null);if(!confirm("Replace both local repertoires with this file?"))return;clearUndo();invalidate();graph=next;study=nextStudy;persist();saveStudy();render()}catch(e){notice(e.message)}finally{$("import").value=""}};

$("export-pgn").onclick=()=>{try{const v=exportRepertoirePGN(graph,color(),root);const url=URL.createObjectURL(new Blob([v.pgn],{type:"application/x-chess-pgn"}));const a=document.createElement("a");a.href=url;a.download="chesslab-"+color()+"-repertoire.pgn";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notice("Exported "+v.lines+" lines; JSON remains the full backup.")}catch(e){notice(e.message)}};
$("import-pgn").onchange=async()=>{const f=$("import-pgn").files[0];if(!f)return;const side=color();try{if(f.size>5_000_000)throw Error("PGN exceeds the 5 MB study limit");const raw=await f.text();if(color()!==side)throw Error("Repertoire colour changed; retry import");const v=importRepertoirePGN(graph,side,raw);if(!v.added){notice("All moves already in the exploration graph; no change.");return}if(!confirm("Merge "+v.games+" PGN game(s), adding "+v.added+" continuations to "+side+" repertoire? "+""+"Existing lines and prepared markers remain."))return;saveEdit(v.graph,structuredClone(study),path,"Merged "+v.added+" PGN continuations.")}catch(e){notice(e.message)}finally{$("import-pgn").value=""}};
// The official pack is a same-origin, independently verified release. Never
// install incomplete downloads, and leave manually installed packs untouched on failure.
async function downloadOfficial(count){
 const release=OFFICIAL_RELEASES[count],buttons=[$("pack-download"),$("pack-download-expanded")];buttons.forEach(b=>b.disabled=true);
 try{
  $("pack-status").textContent="Downloading verified "+count.toLocaleString()+"-position pack…";
  const manifestResponse=await fetch("./packs/"+release.manifest,{cache:"no-cache",signal:AbortSignal.timeout(15000)});
  if(!manifestResponse.ok)throw Error("Official pack not yet available; live analysis remains available");
  const m=await manifestResponse.json();
  if(m.schema!==1||["file","count","depth","sha256","bytes"].some(key=>m[key]!==release[key]))throw Error("Unrecognised release manifest");
  const response=await fetch("./packs/"+release.file,{signal:AbortSignal.timeout(90000)});
  if(!response.ok)throw Error("Pack download failed");
  const bytes=await response.arrayBuffer();
  $("pack-status").textContent="Checking exact release bytes…";
  const data=await installOfficialPack(bytes,count);packAvailable=true;clearReplyCache();clearCoveragePlan();
  $("pack-status").textContent=data.count+" validated positions · depth "+data.depth+(data.persisted?" · saved locally":" · session only");
 }catch(e){$("pack-status").textContent=e.message}finally{buttons.forEach(b=>b.disabled=false)}
}
$("pack-download").onclick=()=>downloadOfficial(1000);
$("pack-download-expanded").onclick=()=>downloadOfficial(10000);
$("pack-import").onchange=async()=>{
 try{const f=$("pack-import").files[0];if(!f)return;if(f.size>25_000_000)throw Error("Pack exceeds 25 MB limit");
 const data=await installPack(JSON.parse(await f.text()));packAvailable=true;clearReplyCache();clearCoveragePlan();
 $("pack-status").textContent=data.count+" validated positions · depth "+data.depth+(data.persisted?" · saved locally":" · session only");
 }catch(e){$("pack-status").textContent=e.message}finally{$("pack-import").value=""}
};
function updateProviderUI(){
 $("analysis-mode").value=prefs.mode;$("precomputed-evals").checked=prefs.verify;
 for(const d of DATABASES){const el=$("db-"+d.id);el.checked=prefs.ids.includes(d.id);el.disabled=prefs.mode==="engine"}
 $("precomputed-evals").disabled=prefs.mode==="engine";
 $("database-status").textContent=LOCAL_IDS.map(id=>{const d=DATABASES.find(x=>x.id===id),v=localInfo(id);return d.short+": "+(v?v.count.toLocaleString()+" indexed positions":id==="classic"?"local index not installed; live API opt-in":"not installed")}).join(" · ");
}
function changeProviders(){
 clearReplyCache();invalidate();clearUndo();
 prefs={mode:$("analysis-mode").value,ids:DATABASES.filter(d=>$("db-"+d.id).checked).map(d=>d.id),verify:$("precomputed-evals").checked};
 // Known coverage is source-dependent. Do not erase saved lines/prepared paths.
 study.white.known={};study.black.known={};saveStudy();
 try{localStorage.setItem(PREF_KEY,JSON.stringify(prefs))}catch{}
 updateProviderUI();render();
 schedulePositionAnalysis(true)
}
$("analysis-mode").onchange=changeProviders;$("precomputed-evals").onchange=changeProviders;
for(const d of DATABASES)$("db-"+d.id).onchange=changeProviders;
$("elite-download").onclick=async()=>{
 const button=$("elite-download");button.disabled=true;
 try{
  $("database-status").textContent="Downloading verified Lichess Elite index…";
  const response=await fetch("./databases/elite-2025-11.json",{signal:AbortSignal.timeout(30000)});
  if(!response.ok)throw Error("Elite index not yet available");
  const v=await installOfficialElite(await response.arrayBuffer());
  prefs.ids=[...new Set([...prefs.ids,"elite"])];updateProviderUI();changeProviders();
  $("database-status").textContent="Lichess Elite: "+v.count.toLocaleString()+" positions · "+v.games.toLocaleString()+" games · "+(v.persisted?"saved locally":"session only");
 }catch(e){$("database-status").textContent=e.message}finally{button.disabled=false}
};
$("database-import").onchange=async()=>{
 const f=$("database-import").files[0];if(!f)return;
 try{
  if(f.size>25_000_000)throw Error("Index exceeds 25 MB limit");
  const v=await installIndex(JSON.parse(await f.text()));
  prefs.ids=[...new Set([...prefs.ids,v.id])];updateProviderUI();changeProviders();
  $("database-status").textContent=v.id+": "+v.count+" positions · "+v.games+" source games · "+(v.persisted?"saved locally":"session only")+" · "+v.attribution;
 }catch(e){$("database-status").textContent=e.message}finally{$("database-import").value=""}
};
function updateWorkspace(){
 const side=color(),kind=rootId(root);$("repertoire-side").textContent="Building for "+(side==="black"?"Black":"White");$("board").setAttribute("aria-label","Interactive chessboard, "+side+" at bottom");
 $("workspace-root").textContent=(courseContext?courseContext.name+" · ":"")+rootLabel(kind);
 $("workspace-saved-count").textContent=Object.keys(graph[side]).length+" saved positions";
 for(const b of document.querySelectorAll("[data-side]"))b.setAttribute("aria-pressed",String(b.dataset.side===side));
}
for(const b of document.querySelectorAll("[data-tool]"))b.addEventListener("click",()=>{
 const target=document.querySelector(b.dataset.tool);if(!target)return;
 if(target instanceof HTMLDetailsElement){const outer=target.closest(".advanced-tools");if(outer)outer.open=true;target.open=true;}
 target.scrollIntoView({block:"nearest",inline:"nearest"});
 const focus=target.matches("details")?target.querySelector("summary"):target.querySelector("button,select,a");
 focus?.focus({preventScroll:true})
});
for(const d of document.querySelectorAll(".advanced-tools > details"))d.addEventListener("toggle",()=>{if(d.open)d.closest(".advanced-tools").open=true});
for(const b of document.querySelectorAll("[data-side]"))b.onclick=()=>{if(color()===b.dataset.side)return;$("color").value=b.dataset.side;$("color").dispatchEvent(new Event("change"))};
$("reply-speed").onchange=()=>{try{localStorage.setItem("chesslab-opening-reply-speed",$("reply-speed").value)}catch{}};
try{if(localStorage.getItem("chesslab-opening-reply-speed")==="fast")$("reply-speed").value="fast"}catch{}
$("token").addEventListener("input",clearReplyCache);
attachBoardDrag($("board"),{canStart:sq=>!atHorizon()&&!pending.length&&!game.isGameOver()&&game.get(sq)?.color===game.turn(),drop:(from,to)=>{selected=from;click(to)},cancel:()=>{}});
updateProviderUI();
let paused=false;try{paused=localStorage.getItem("chesslab-opening-auto-paused")==="yes"}catch{}
if(courseContext||standalone){$("color").value=courseContext?.color||editing?.v.color||(["white","black"].includes(requested.get("color"))?requested.get("color"):"white");$("color").disabled=!!courseContext;$("auto").checked=false}else{if(["white","black"].includes(requested.get("color")))$("color").value=requested.get("color");$("auto").checked=!paused&&!requested.has("manual")}let analyseDefault=creator;try{const saved=localStorage.getItem(AUTO_ANALYSIS_KEY);if(saved==="on"||saved==="off")analyseDefault=saved==="on"}catch{}$("auto-analyse").checked=analyseDefault;setupCourseSave();render();
const startupEpoch=epoch;
Promise.all([restorePack(),restoreIndexes()]).then(([data])=>{clearReplyCache();updateProviderUI();if(data){packAvailable=true;$("pack-status").textContent=data.count+" validated positions · depth "+data.depth+" · saved locally"}if(epoch===startupEpoch)schedulePositionAnalysis(true)});


function setupCourseSave(){
 const q=$("course-save"),assign=$("course-assign"),dialog=$("save-dialog"),course=$("save-course"),chapter=$("save-chapter"),section=$("save-section"),name=$("save-name");
 q.hidden=false;if(assign)assign.hidden=false;
 function returnLink(){if(courseContext){$("course-return").hidden=false;$("course-return").href="course.html?"+new URLSearchParams({course:courseContext.id})}else if(standalone){$("course-return").hidden=false;$("course-return").href="inbox.html"}}
 returnLink();
 if(courseContext||standalone){for(const id of ["reset-current","reset-both","import","import-pgn","export","export-pgn"])$(id).disabled=true;$("mark").hidden=true;$("reset-current").closest("details").hidden=true}
 $("course-note").textContent=courseContext?[courseContext.name,editing?.ch?.name,editing?.s?.name].filter(Boolean).join(" / "):"Save independently or assign to a course, chapter or section.";
 let data;
 function sections(want=""){const c=data.courses.find(x=>x.id===course.value),ch=c?.chapters.find(x=>x.id===chapter.value);section.replaceChildren(new Option("No section",""),...(ch?.sections||[]).map(s=>new Option(s.name,s.id)));section.value=[...section.options].some(o=>o.value===want)?want:"";section.disabled=!ch}
 function chapters(want="",sec=""){const c=data.courses.find(x=>x.id===course.value);chapter.replaceChildren(new Option("No chapter",""),...(c?.chapters||[]).map(ch=>new Option(ch.name,ch.id)));chapter.value=[...chapter.options].some(o=>o.value===want)?want:"";chapter.disabled=!c;sections(sec)}
 function openSave(assignCourse=false){if(!path.length){notice("Play at least one move before saving.");return}try{data=readCourses();course.replaceChildren(new Option("Unassigned variation",""),...data.courses.map(c=>new Option(c.name+" ("+c.color+")",c.id)));const want=courseContext?.id||(assignCourse?data.courses.find(c=>c.color===color())?.id||"":"");course.value=want;chapters(editing?.ch?.id||(!editing&&requested.get("chapter"))||"",editing?.s?.id||(!editing&&requested.get("section"))||"");name.value=editing?.v.name||notation(path).slice(0,100);$("save-as-new").checked=false;$("save-as-new-label").hidden=!editing;$("save-line-preview").textContent=notation(path);$("save-dialog-status").textContent="";dialog.showModal()}catch(e){notice(e.message)}}
 q.onclick=()=>openSave(false);if(assign)assign.onclick=()=>openSave(true);
 course.onchange=()=>chapters();chapter.onchange=()=>sections();$("save-cancel").onclick=()=>dialog.close();
 $("save-form").onsubmit=e=>{e.preventDefault();try{const target=data.courses.find(c=>c.id===course.value);if(target&&target.color!==color()&&!confirm("Save for the other learner colour?"))return;const v=changeCourses(d=>saveVariation(d,course.value,chapter.value,section.value,name.value,path,$("save-as-new").checked?null:editing?.v.id||null,color()));data=readCourses();courseContext=course.value?locate(data,course.value):null;editing=allVariations(data).find(x=>x.v.id===v.id);dialog.close();const url=courseContext?"studio.html?"+new URLSearchParams({course:courseContext.id,variation:v.id,manual:"1"}):"studio.html?"+new URLSearchParams({unassigned:v.id,manual:"1"});location.replace(url)}catch(e){$("save-dialog-status").textContent=e.message}};
}
