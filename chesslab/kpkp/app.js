
"use strict";
const R=Rules,$=id=>document.getElementById(id),LESSONS={"critical":["Critical pawn races","Calculate both promotion threats. Check whether either promotion gives check, whether a queen can stop the opposing pawn, and whether the resulting queen ending is won or drawn. A single inaccurate tempo can change the result."],"races":["Pawn races","Count the moves to promotion for both sides, including a possible initial double step. Then calculate whether either king can capture or block a pawn, whether a promotion gives check, and whether the new piece can stop the other pawn. The first promotion does not necessarily win."],"contact":["Pawn contact","When pawns occupy neighbouring files, advances change their capture squares. A pawn exchange can lead to a winning or drawn king-and-pawn ending; analyse that resulting position before deciding. En passant is possible immediately after a qualifying double step."],"blockade":["Blocked pawns","Opposing pawns on the same file cannot pass through one another. King access and the side to move can decide the ending. Calculate which king can attack the opposing pawn without abandoning its own."],"king":["King activity","The king can approach one pawn while controlling a square needed to intercept the other. Compare routes, rather than relying only on distance to the pawn. The Réti idea illustrates how diagonal king moves can serve two objectives at once, but not every position in this group is a Réti manoeuvre."],"tempo":["Tempo sensitivity","For these positions changing the starting side to move changes the theoretical outcome. Calculate what each legal move concedes. Do not assume that all tempo-sensitive positions are reciprocal zugzwangs or direct opposition."]},KEY="chesslab-kpkp-v1",DAY=86400000;
const puzzleHint=ChessLabPuzzleHint.create();
let referencePolicy=2,cacheFiles={},rawShards=new Map(),rawFacts=new Map(),replyPolicy=2,positions=[],list=[],idx=0,p=null,s=null,states=[],history=[],choices=null,selected=-1,pending=[],ended=false,busy=false,demo=false,stepIndex=0,assisted=false,mistake=false,recorded=false,epoch=0,cache=new Map(),liveCache=new Map(),request=null,retryAction=null;
let playedFrames=[],replayAt=-1,checkpoint=null,fullOverride=false;
let store={reviews:{},cycle:null,archive:[]},persist=true;try{let x=JSON.parse(localStorage.getItem(KEY)||"null");if(x&&x.reviews&&Array.isArray(x.archive))store=x}catch{persist=false}

const EXAM_KEY="chesslab-kpkp-exams-v1";
let examActive=false,examMoves=[],examStarted=0,examReport=null,examArchive=[];
try{let a=JSON.parse(localStorage.getItem(EXAM_KEY)||"[]");if(Array.isArray(a))examArchive=a.filter(x=>x&&typeof x.id==="string"&&["finished","abandoned"].includes(x.status)).slice(-200)}catch{}
function startExamState(){
 examActive=$("mode").value==="exam";examMoves=[];examStarted=Date.now();examReport=null;
 if(examActive&&store.cycle?.running){let c=store.cycle;c.elapsed=elapsed(c);c.running=false;save()}
}
function recordExam(status,result=null){
 if(!examActive||!p||recorded)return;
 recorded=true;
 if(status==="finished")examReport=Examination.summarize(p.objective,result,examMoves,Date.now()-examStarted);
 examArchive.push({id:p.id,status,date:Date.now(),...(examReport||{goal:p.objective,moves:examMoves.length,elapsed:Math.max(0,Date.now()-examStarted)})});
 examArchive=examArchive.slice(-200);
 try{localStorage.setItem(EXAM_KEY,JSON.stringify(examArchive))}catch{}
}
function examUI(){
 const locked=examActive&&!ended;
 $("examReport").hidden=!examActive||!examReport;
 Examination.render($("examReport"),examActive?examReport:null);
 if(examActive&&examReport?.first&&replayAt<0&&replayAvailable()){
  const b=document.createElement("button");b.textContent="Review first error";
  b.onclick=()=>{openReplay();seekReplay(examReport.first.ply-1)};
  $("examReport").append(b)
 }
 $("examStats").hidden=!examActive;
 if(examActive){
  const completed=examArchive.filter(x=>x.status==="finished"),wins=completed.filter(x=>x.success).length,perfect=completed.filter(x=>x.perfect).length;
  $("examStats").textContent="Local examination history (last 200 attempts): "+completed.length+" finished · "+wins+" objectives achieved · "+perfect+" error-free · "+examArchive.filter(x=>x.status==="abandoned").length+" abandoned.";
 }
 $("lesson").hidden=examActive;$("difficultyEvidence").hidden=examActive;
 $("hint").hidden=examActive;$("demo").hidden=examActive;
 $("hint").disabled=examActive||$("hint").disabled;$("demo").disabled=examActive||$("demo").disabled;
 for(const e of document.querySelectorAll(".completion-note"))e.hidden=examActive;
 $("fullEnding").disabled=examActive||$("fullEnding").disabled;
 $("cycle").hidden=examActive;
 $("pause").hidden=examActive;
 $("clear").hidden=examActive;
 for(const id of ["theme","difficulty","collection"]){$(id).disabled=locked}
 if(examActive&&p){
  $("category").textContent="Examination · "+(idx+1)+"/"+list.length;
  $("objective").textContent=p.objective===1?"White to move — win":"White to move — hold at least a draw";
  $("instruction").textContent="All legal moves are accepted. Play to a formal training game result. No hints or evaluation during play. Review your actual line after completion. A third occurrence or 100 half-moves is treated as a draw (checkmate takes precedence).";
  $("reset").disabled=locked;$("prev").disabled=locked||idx===0;
  $("skip").textContent="Abandon exam";
  if(locked)$("alternatives").replaceChildren();
 }else{$("skip").textContent="Skip"}
}

function save(){try{localStorage.setItem(KEY,JSON.stringify(store))}catch{persist=false}$("storage").textContent=persist?"Progress saved on this device.":"Local storage unavailable; session-only progress."}
function due(a){return !store.reviews[a.id]||store.reviews[a.id].due<=Date.now()}
function elapsed(c){return c?c.elapsed+(c.running?Math.max(0,Date.now()-c.started):0):0}
function fmt(ms){let sec=Math.floor(ms/1000);return [Math.floor(sec/3600),Math.floor(sec/60)%60,sec%60].map(v=>String(v).padStart(2,"0")).join(":")}
function stats(){$("total").textContent=positions.length||"—";$("due").textContent=positions.filter(due).length;let c=store.cycle,n=c?Object.keys(c.results).length:0;$("progress").textContent=c?n+" / "+c.ids.length+" · "+(n?Math.round(100*Object.values(c.results).filter(Boolean).length/n)+"%":"—"):"—";$("timer").textContent=fmt(elapsed(c));$("pause").disabled=!c||c.complete;$("pause").textContent=c&&c.running?"Pause cycle":"Resume cycle";$("cycle").disabled=!positions.length}
function note(msg,bad=false){$("feedback").textContent=msg;$("feedback").classList.toggle("bad",bad)}
function review(ok){if(examActive){recordExam('abandoned');return}if(recorded||!p)return;recorded=true;let n=ok?(store.reviews[p.id]?.streak||0)+1:0;store.reviews[p.id]={streak:n,due:Date.now()+(ok?[1,3,7,14,30,60,120][Math.min(n-1,6)]*DAY:600000),success:ok};let c=store.cycle;if($("mode").value==="cycle"&&c&&!c.complete&&c.ids.includes(p.id)&&!Object.hasOwn(c.results,p.id)){c.results[p.id]=ok;if(Object.keys(c.results).length===c.ids.length){c.elapsed=elapsed(c);c.running=false;c.complete=true;note("Cycle complete. "+fmt(c.elapsed)+" · "+Math.round(100*Object.values(c.results).filter(Boolean).length/c.ids.length)+"% unassisted accuracy.")}}save();stats()}
function matchesTheme(a,t){if(t==="all")return true;let ev=a.humanEvidence,kind=a.raceEvidence?.kind;if(t==="critical")return !!a.raceEvidence||!!ev?.bothQueen||!!ev?.blackThreatPlies?.length;if(t==="both-queen")return ev?!!ev.bothQueen:kind==="both-queen";if(t==="stop-promotion")return kind==="stop-promotion";if(t==="black-threat")return !!ev?.blackThreatPlies?.length;if(t==="mixed-resources")return !!ev?.mixed;return a.theme===t}

let difficultyProfiles=new Map();
function classifyDifficulty(rows){
 difficultyProfiles=new Map(rows.map(a=>[a.id,Difficulty.fromKpkp(a)]));
 for(const option of $("collection").options){
  const available=rows.some(a=>matchesCollection(a,option.value));
  option.disabled=!available;
  if(!available&&option.value!=="all")option.textContent+=" (no verified positions)";
 }
}
function matchesCollection(a,collection=$("collection").value){
 if(collection==="race")return !!a.humanEvidence?.bothQueen||!!a.humanEvidence?.blackThreatPlies?.length||a.raceEvidence?.kind==="both-queen"||a.raceEvidence?.kind==="stop-promotion";
 return Difficulty.matches(difficultyProfiles.get(a.id),collection,a.objective===0);
}
function matchesDifficulty(a){return ($("difficulty").value==="all"||difficultyProfiles.get(a.id)?.level===$("difficulty").value)&&matchesCollection(a)}

function filtered(){return positions.filter(a=>matchesTheme(a,$("theme").value)&&matchesDifficulty(a))}
function refresh(){let mode=$("mode").value;list=mode==="cycle"&&store.cycle?store.cycle.ids.map(id=>positions.find(a=>a.id===id)).filter(Boolean):filtered().filter(a=>mode!=="due"||due(a));idx=0;reset()}
function stop(){epoch++;if(request)request.abort();request=null;busy=false;retryAction=null;$("retry").hidden=true}
function reset(preserve=false,prepareNow=true){puzzleHint.clear();ChessLabTraining.reset();playedFrames=[];replayAt=-1;checkpoint=null;fullOverride=false;startExamState();let a=assisted,m=mistake,r=recorded;stop();p=list[idx]||null;$("difficultyEvidence").textContent=p?Difficulty.description(difficultyProfiles.get(p.id)):"";s=p?R.parse(p.fen):null;states=s?[s]:[];history=[];selected=-1;pending=[];choices=null;ended=!p;demo=false;stepIndex=0;assisted=preserve?a:false;mistake=preserve?m:false;recorded=preserve?r:false;cache=new Map(p?p.states.map(x=>[x[0],x]):[]);liveCache=new Map();closePromotion();$("alternatives").replaceChildren();$("lesson").replaceChildren();if(!p){$("category").textContent="No exercises";$("objective").textContent="No matching exercises";note("Change filters or review mode.");render();return}
$("category").textContent=(p.humanEvidence?.bothQueen?"Critical race · Both sides queen":p.humanEvidence?.blackThreatPlies?.length?"Critical race · Black promotion threat":p.raceEvidence?"Critical race · "+(p.raceEvidence.kind==="both-queen"?"Competing promotions":"Avoid losing promotion"):LESSONS[p.theme][0])+" · "+difficultyProfiles.get(p.id).level+" · "+(idx+1)+"/"+list.length;$("objective").textContent=p.objective?"White to move — win":"White to move — draw";let h=document.createElement("h3"),q=document.createElement("p");let lesson=p.raceEvidence?LESSONS.critical:LESSONS[p.theme];h.textContent=lesson[0];q.textContent=lesson[1];$("lesson").append(h,q);note("Your turn. Find a move that preserves the objective.");render();if(prepareNow)prepare(epoch)}
function render(){queueMicrotask(()=>ChessLabTraining.sync());
 if(s&&!demo&&replayAt<0){let prior=playedFrames[history.length],same=prior&&R.fen(prior.state)===R.fen(s);
 playedFrames[history.length]={state:s,ended,checkpoint,label:history.at(-1)||"",options:ended&&!checkpoint?[]:choices?choices.map(a=>({uci:a.uci,san:a.san,v:a.v})):same?prior.options:null}}
 const frame=replayAt>=0?playedFrames[replayAt]:null,view=frame?.state||s,viewHistory=frame?playedFrames.slice(1,replayAt+1).map(x=>x.label):history;
 let b=$("board");b.replaceChildren();let playable=!frame&&s&&!ended&&!busy&&!demo&&s.t==="w"&&!!choices;let ms=playable?R.legal(s):[];for(let j=0;j<64;j++){let i=(7-(j>>3))*8+j%8,pc=view?view.b[i]:".",btn=document.createElement("button");btn.className="sq "+((i%8+(i>>3))%2?"light":"dark")+(!frame&&selected===i?" selected":"")+(ms.some(m=>m.f===selected&&m.to===i)?" target":"");btn.dataset.square=R.sq(i);btn.setAttribute("aria-label",R.sq(i)+(pc!=="."?" "+pc:""));if(pc!=="."){let img=document.createElement("img");img.src=ChessLabAppearance.piece(R.color(pc)+pc.toUpperCase(),"../v02/pieces/"+R.color(pc)+pc.toUpperCase()+".svg");img.className="piece-art";img.alt="";img.draggable=false;btn.append(img)}if(j%8===0){let x=document.createElement("span");x.className="coord";x.textContent=(i>>3)+1;btn.append(x)}if(j>=56){let x=document.createElement("span");x.className="coord file";x.textContent=R.sq(i)[0];btn.append(x)}btn.disabled=!playable;btn.onclick=()=>click(i);b.append(btn)}
$("fen").textContent=view?R.fen(view):"";$("history").textContent=viewHistory.map((m,i)=>(i%2===0?(1+Math.floor(i/2))+". ":"")+m).join(" ");$("moveCount").textContent=frame?replayAt+" / "+(playedFrames.length-1)+" half-moves":Math.ceil(history.length/2)+" White moves · "+history.length+" half-moves";$("turnState").textContent=frame?"Reviewing your line · "+(frame.checkpoint?"Training checkpoint":frame.ended?"Ending reached":view.t==="w"?"White to move":"Black to move"):!p?"No exercise":ended?(checkpoint?"Training objective completed":"Ending reached"):demo?"Solution demonstration":busy?"Checking tablebase…":retryAction?"Lookup paused":s.t==="w"?"Your turn — White":"Computer — Black";$("next").disabled=!p||!ended;$("prev").disabled=idx===0||busy;$("skip").disabled=!p||ended;$("reset").disabled=!p;$("hint").disabled=!playable;if(window.ChessLabPuzzlePhase){const active=!!playable&&!examActive&&!pending.length;puzzleHint.draw(b,active);puzzleHint.button($("hint"),active)}$("demo").disabled=!p;$("step").hidden=!demo||ended;$("continueEnding").hidden=!checkpoint||replayAt>=0||($("mode").value==="cycle"&&!!store.cycle&&!store.cycle.complete);$("fullEnding").disabled=replayAt>=0||($("mode").value==="cycle"&&!!store.cycle&&!store.cycle.complete);$("fullEnding").title=$("mode").value==="cycle"&&store.cycle&&!store.cycle.complete?"Cycle completion mode is fixed: "+(store.cycle.completionMode||"full"):"Choose full endings for practice and future cycles.";$("retry").hidden=!retryAction;stats();examUI();refreshReplayUI()}
function referenceRow(s,h=states){
 if(!p||h.length>p.states.length)return null;
 for(let i=0;i<h.length;i++)if(R.fen(h[i])!==p.states[i][0])return null;
 return p.states[h.length-1];
}
function checkedRaw(s,rows){
 let ms=R.legal(s);
 if(!Array.isArray(rows)||rows.length!==ms.length||new Set(rows.map(a=>a[0])).size!==ms.length)throw Error("Tablebase move list mismatch");
 return rows.map(([uci,san,w,d])=>{let m=ms.find(x=>x.uci===uci);if(!m||R.san(s,m)!==san||![-2,-1,0,1,2].includes(w)||!Number.isFinite(d))throw Error("Invalid tablebase move facts");return {uci,san,w,d,m}})
}
class PrecisionCacheMiss extends Error{}
async function loadRaw(s,e,localOnly=false){
 let k=R.positionKey(s);
 if(!rawFacts.has(k)&&cacheFiles[p?.cacheShard||p?.theme]){
  let theme=p.cacheShard||p.theme;
  if(!rawShards.has(theme))rawShards.set(theme,fetch(cacheFiles[theme]).then(async r=>{if(!r.ok)throw Error("Verified cache file unavailable");return r.json()}).then(rows=>{for(let [key,v] of Object.entries(rows))rawFacts.set(key,v)}).catch(err=>{rawShards.delete(theme);throw err}));
  await rawShards.get(theme);
 }
 if(e!==epoch)throw Error("Cancelled analysis");
 if(rawFacts.has(k))return checkedRaw(s,rawFacts.get(k));
 if(localOnly)throw new PrecisionCacheMiss("Policy 7 local cache miss");
 let controller=new AbortController();request=controller;let timer=setTimeout(()=>controller.abort(),12000);
 try{
  // Query at a fresh clock. The position's actual clock and repetition history
  // are applied locally, never taken from a cached historical outcome.
  let response=await fetch("https://tablebase.lichess.ovh/standard?fen="+encodeURIComponent(k+" 0 1"),{signal:controller.signal,cache:"default"});
  if(!response.ok)throw Error("Tablebase HTTP "+response.status);
  let data=await response.json();
  const wdl={"win":2,"loss":-2,"draw":0,"cursed-win":1,"blessed-loss":-1};
  if(!Array.isArray(data.moves))throw Error("Invalid tablebase response");
  let rows=data.moves.map(a=>[a.uci,a.san,a.checkmate?-2:wdl[a.category],a.dtz??0]);
  let parsed=checkedRaw(s,rows);if(e===epoch)rawFacts.set(k,rows);return parsed
 }finally{clearTimeout(timer);if(request===controller)request=null}
}
async function analyze(s,e,h=states,forceLive=false){
 let row=referenceRow(s,h);
 // Historical corpus may be served during staging. Use stored outcomes only
 // on exactly the verified path; never reuse them for a different repetition history.
 if(referencePolicy<5&&row&&!forceLive&&s.half<90){
  let ms=R.legal(s);
  return row[2].map(a=>{let m=ms.find(x=>x.uci===a[0]);if(!m||R.san(s,m)!==a[1])throw Error("Legacy move mismatch");let n=R.apply(s,m),end=R.terminal(n,[...h,n]);return {uci:a[0],san:a[1],v:end?(s.t==="w"?end.v:-end.v):a[2],m,meta:a[3]||null}}).sort((a,b)=>b.v-a.v)
 }
 let a=await Adjudication.options(R,s,h,n=>loadRaw(n,e));
 if(e!==epoch)return null;
 if(row&&referencePolicy>=5){
  let metas=new Map(row[2].map(x=>[x[0],x[3]]));
  if(a.some(x=>x.v!==row[2].find(y=>y[0]===x.uci)?.[2]))throw Error("Reference outcome disagrees with current history");
  a=a.map(x=>({...x,meta:metas.get(x.uci)||null}));
  // White reference choice is deterministic; all other correct moves remain playable.
  if(s.t==="w")a.sort((x,y)=>y.v-x.v||Number(y.uci===row[1])-Number(x.uci===row[1]))
 }
 return a
}
async function challengingBlack(s,options,e){
 let best=Math.max(...options.map(a=>a.v)), candidates=options.filter(a=>a.v===best);
 if(examActive&&best===1){
  // After a learner error, Black must convert its actual win.
  const metric=a=>{const n=R.apply(s,a.m),end=R.terminal(n,[...states,n]);
   return [end?.v===-1?0:1,n.half===0?0:1,Math.abs(a.dtz??0),Number(states.some(x=>R.positionKey(x)===R.positionKey(n)))]};
  const cmp=(a,b)=>{for(let i=0;i<a.length;i++)if(a[i]!==b[i])return a[i]-b[i];return 0};
  candidates.sort((a,b)=>cmp(metric(a),metric(b))||a.uci.localeCompare(b.uci));
  const tier=metric(candidates[0]);candidates=candidates.filter(a=>cmp(metric(a),tier)===0);
 }
 if(candidates.length===1)return candidates[0];
 let verified=referencePolicy>=5&&referenceRow(s,states);if(verified){let best=candidates.find(a=>a.uci===verified[1]);if(!best)throw Error("Reference Black move not outcome-preserving");return best}
 // Published reference positions have all successor pressure metrics computed offline.
 const cached=candidates.every(a=>Array.isArray(a.meta));
 // Older reference data has WDL but no DTZ / pressure metadata. Obtain actual tablebase values instead of silently using the old arbitrary tie-break.
 if(!cached&&candidates.some(a=>a.dtz===undefined)){let exact=await analyze(s,e,states,true);if(e!==epoch||!exact)return null;best=Math.max(...exact.map(a=>a.v));candidates=exact.filter(a=>a.v===best);if(candidates.length===1)return candidates[0]}
 const tactics=replyPolicy>=5?new Map(Tactical.batch(R,s,candidates.map(a=>a.m)).map(x=>[x.uci,x.score])):new Map();
 if(cached)return Challenge.order(candidates.map(a=>{let next=R.apply(s,a.m),end=R.terminal(next,[...states,next]),repeats=states.filter(h=>R.positionKey(h)===R.positionKey(next)).length+1,meta=a.meta.slice();meta[1]=Number(!!end);meta[4]=Math.min(2,repeats);if(replyPolicy>=3){let [active,support]=Challenge.raceMetrics(R,s,a.m,next,end);meta[6]=active;meta[7]=support}if(replyPolicy>=4){let [count,value]=Challenge.retention(R,next,end);meta[8]=count;meta[9]=value}if(replyPolicy>=5)meta[10]=tactics.get(a.uci);if(replyPolicy>=6)meta[11]=Challenge.defendedRetention(R,next,end);return {...a,meta}}))[0];
 // Live branch: exact WDL first, next-zeroing distance for decisive outcomes.
 // Never query inferior moves. Use local pressure only to shortlist equally
 // valued replies when there are many, then probe up to four successors.
 for(const a of candidates){let n=R.apply(s,a.m),terminal=R.terminal(n,[...states,n]);a.next=n;a.end=terminal;let d=n.half===0||terminal?1:Number.isFinite(a.dtz)?1+Math.abs(a.dtz):0;
 a.meta=[d,Number(!!terminal),terminal?0:R.legal(n).length,terminal?0:R.legal(n).length,Math.min(2,1+states.filter(h=>R.positionKey(h)===R.positionKey(n)).length),Number(R.checked(n))];if(replyPolicy>=3)a.meta.push(...Challenge.raceMetrics(R,s,a.m,n,terminal));if(replyPolicy>=4)a.meta.push(...Challenge.retention(R,n,terminal));if(replyPolicy>=5)a.meta.push(tactics.get(a.uci));if(replyPolicy>=6)a.meta.push(Challenge.defendedRetention(R,n,terminal))}
 let sorted=Challenge.order(candidates),top=sorted[0],primary=a=>Challenge.rank(a).slice(0,8).join("|");
 let group=sorted.filter(a=>primary(a)===primary(top));
 // No network probes solely for practical difficulty. All tied candidates
 // must have complete, history-aware local lookahead or all use Policy 6.
 if(replyPolicy>=7&&group.length>1&&s.b.some(p=>p==='P'||p==='p')){
  try{
   const localOptions=(n,h)=>Adjudication.options(R,n,h,x=>loadRaw(x,e,true));
   const scores=await Precision.evaluate(R,s,states,group,localOptions);
   if(e!==epoch)return null;
   if(scores){
    const complete=[];
    for(const a of group){
     let child=a.end?[]:await localOptions(a.next,[...states,a.next]);
     if(e!==epoch)return null;
     let v=Math.max(...child.map(x=>x.v)),meta=a.meta.slice();
     meta[2]=child.filter(x=>x.v===v).length;meta[3]=child.length;meta[12]=scores.get(a.uci);
     complete.push({...a,meta})
    }
    return Challenge.order(complete)[0]
   }
  }catch(err){if(e!==epoch)return null;if(!(err instanceof PrecisionCacheMiss))throw err}
 }
 let tied=group.slice(0,4);
 // A unique WDL/DTZ choice already gives the strongest primary defence.
 if(tied.length===1)return tied[0];
 for(const a of tied){if(a.end)continue;let child=await analyze(a.next,e,[...states,a.next]);if(e!==epoch||!child)return null;let v=Math.max(...child.map(x=>x.v));a.meta[2]=child.filter(x=>x.v===v).length;a.meta[3]=child.length}
 return Challenge.order(tied)[0]
}
function finish(end){checkpoint=null;ended=true;busy=false;choices=null;selected=-1;pending=[];closePromotion();if(examActive){recordExam("finished",end.v);note(end.text+" Examination complete. See the report.");render();ChessLabTraining.completed();return}let ok=end.v===p.objective;note((demo?"Demonstration finished. ":ok?"Exercise complete! ":"Objective not reached. ")+end.text+(demo?"":ok?(assisted||mistake?" Scheduled for review.":" All moves played successfully."):" Try again."),!ok&&!demo);if(!demo){if(!recorded)window.ChessLabPuzzlePhase?.record(p,ok,!assisted&&!mistake);review(ok&&!assisted&&!mistake)}render();ChessLabTraining.completed()}
function fullEndingRequired(){
 const c=store.cycle;
 return examActive||fullOverride||($("mode").value==="cycle"&&c&&!c.complete?c.completionMode!=="checkpoint":$("fullEnding").checked)
}
function maybeCheckpoint(options){
 const c=Completion.fromKpkp(R,s,p.objective,options,{played:history.length,terminal:ended,full:fullEndingRequired()});
 if(!c)return false;
 checkpoint=c;ended=true;busy=false;selected=-1;pending=[];closePromotion();
 showAlternatives(options,p.objective,s,false);note(($("mode").value==="cycle"&&store.cycle&&!store.cycle.complete?Completion.describe(c).replace(" You may continue the full ending."," Full continuation is available outside the active timed cycle."):Completion.describe(c))+(demo?"":assisted||mistake?" Scheduled for review.":" Exercise complete!"));if(!demo){if(!recorded)window.ChessLabPuzzlePhase?.record(p,true,!assisted&&!mistake);review(!assisted&&!mistake)}render();ChessLabTraining.completed();return true
}
$("continueEnding").onclick=()=>{
 if(!checkpoint||replayAt>=0||($("mode").value==="cycle"&&store.cycle&&!store.cycle.complete))return;
 checkpoint=null;fullOverride=true;ended=false;
 $("alternatives").replaceChildren();note("Continuing to the formal game result. Your recorded exercise result is unchanged.");
 if(demo){showDemoAlternatives();render()}else prepare(epoch)
};
function play(m){puzzleHint.clear();history.push(R.san(s,m));s=R.apply(s,m);states.push(s);selected=-1;pending=[];choices=null;closePromotion();let end=R.terminal(s,states);if(end){finish(end);return true}render();return false}
async function prepare(e){if(e!==epoch||!s||ended||demo)return;busy=true;retryAction=null;render();try{let a=await analyze(s,e);if(e!==epoch||!a)return;choices=a;busy=false;if(!choices.length)throw Error("No legal options");if(s.t==="b"){busy=true;render();let best=await challengingBlack(s,choices,e);if(e!==epoch||!best)return;busy=false;let label=best.san;if(play(best.m))return;note("Black played "+label+". Your turn again.");await prepare(e)}else{if(maybeCheckpoint(choices))return;note(examActive?"Your turn — White.":history.length?"Your turn. Continue to the training objective.":"Your turn — White.");render()}}catch(err){if(e!==epoch)return;busy=false;choices=null;retryAction=()=>prepare(e);note("Tablebase lookup unavailable. Retry to continue; no move has been guessed. "+err.message,true);render()}}
function submit(m){if(replayAt>=0||busy||ended||demo||!choices)return;let a=choices.find(x=>x.uci===m.uci);if(!a)return;if(examActive){examMoves.push(Examination.decision(history.length+1,a.san,choices,a.uci));}else if(a.v!==p.objective){mistake=true;selected=-1;let ev=p.raceEvidence;if(history.length===0&&ev?.whiteMistake===m.uci){let after=R.apply(s,m),reply=R.legal(after).find(x=>x.uci===ev.blackQueen);note(a.san+" allows "+(reply?R.san(after,reply):"Black to promote")+" and "+(ev.mistakeOutcome<0?"loses":"throws away the win")+". Find a better move.",true)}else note(a.san+(p.objective?" gives up the winning advantage. Reconsider.":" loses the draw. You can no longer hold. Reconsider."),true);render();return}$("alternatives").replaceChildren();if(!play(m))prepare(epoch)}
function closePromotion(){pending=[];let d=$("promotion");if(d.open)d.close()}
function openPromotion(ms){pending=ms;let d=$("promotion");d.querySelectorAll("[data-promo]").forEach(b=>{b.disabled=!ms.some(m=>m.promo===b.dataset.promo)});$("promotion-help").textContent="Promote on "+R.sq(ms[0].to)+". Choose a piece (Q, R, B or N).";note("Choose a promotion piece to complete your move.");if(!d.open)d.showModal();let first=d.querySelector("[data-promo=q]:not(:disabled)")||d.querySelector("[data-promo]:not(:disabled)");if(first)first.focus()}
function choosePromotion(kind){let m=pending.find(m=>m.promo===kind);if(!m)return;closePromotion();submit(m)}
function cancelPromotion(){closePromotion();note("Promotion cancelled. Choose a destination or another move.");render()}
function click(i){if(replayAt>=0||!s||s.t!=="w"||busy||ended||demo||!choices||pending.length)return;if(R.color(s.b[i])==="w"){selected=selected===i?-1:i;render();return}let ms=R.legal(s).filter(m=>m.f===selected&&m.to===i);if(ms.some(m=>m.promo)){openPromotion(ms)}else if(ms.length===1)submit(ms[0]);else note("Select a highlighted legal destination.",true)}
document.querySelectorAll("[data-promo]").forEach(b=>b.onclick=()=>choosePromotion(b.dataset.promo));$("cancel").onclick=cancelPromotion;$("promotion").addEventListener("cancel",e=>{e.preventDefault();cancelPromotion()});$("promotion").addEventListener("keydown",e=>{let k=e.key.toLowerCase();if(["q","r","b","n"].includes(k)&&!e.ctrlKey&&!e.metaKey&&!e.altKey){e.preventDefault();choosePromotion(k)}});
// Display outcomes in White's perspective, but highlight the best moves for
// the side actually to move. During a demonstration, use the independently
// verified reference row on the exact current history; no remote lookup.
function showAlternatives(options,best,position=s,terminal=ended){
 let el=$("alternatives");el.replaceChildren();if(!position||terminal||!options.length)return;
 for(let a of options){let row=document.createElement("div"),l=document.createElement("span"),v=document.createElement("span"),white=position.t==="w"?a.v:-a.v;l.textContent=a.san;v.textContent=white===1?"White wins":white===0?"Draw":"Black wins";v.className=a.v===best?"correct":"incorrect";row.append(l,v);el.append(row)}
}
function showDemoAlternatives(){
 $("alternatives").replaceChildren();if(!s||ended)return true;
 let ref=referenceRow(s,states);
 if(!ref||!ref[2].length){note("Reference tablebase data does not match the current position.",true);return false}
 let legal=R.legal(s),options=ref[2].map(a=>({uci:a[0],san:a[1],v:a[2]}));
 if(options.length!==legal.length||new Set(options.map(a=>a.uci)).size!==legal.length||options.some(a=>{let m=legal.find(m=>m.uci===a.uci);return !m||R.san(s,m)!==a.san||![-1,0,1].includes(a.v)})){note("Reference tablebase move list does not match local rules.",true);return false}
 if(maybeCheckpoint(options))return true;
 showAlternatives(options,Math.max(...options.map(a=>a.v)));return true
}
$("hint").onclick=()=>{if(examActive||!choices||!s||ended||busy||demo||replayAt>=0||pending.length||s.t!=="w")return;if(window.ChessLabPuzzlePhase){const a=choices.find(x=>x.v===p.objective);if(!a||!puzzleHint.reveal(a.uci))return;assisted=true;selected=-1;$("alternatives").replaceChildren();const u=a.uci;note(puzzleHint.level===1?"Consider the highlighted piece.":"Follow the arrow."+(u[4]?" Promote to "+({q:"queen",r:"rook",b:"bishop",n:"knight"}[u[4]])+".":""));render();return}assisted=true;showAlternatives(choices,p.objective);note("Compare the outcomes of candidate moves.")};
$("demo").onclick=()=>{if(examActive||!p||replayAt>=0)return;let actual=playedFrames;reset(true,false);playedFrames=actual;stop();assisted=true;review(false);demo=true;note("Step through the verified reference variation.");showDemoAlternatives();render()};
$("step").onclick=()=>{if(!demo||ended||stepIndex>=p.pv.length)return;let m=R.legal(s).find(m=>m.uci===p.pv[stepIndex]);if(!m){$("alternatives").replaceChildren();note("Reference line does not match local rules.",true);return}stepIndex++;let terminal=play(m);if(!showDemoAlternatives()||terminal||checkpoint)return;if(stepIndex>=p.pv.length){note("Reference line did not reach a terminal result.",true);return}note("Demonstration: "+history.at(-1))};
$("retry").onclick=()=>{if(retryAction)retryAction()};$("reset").onclick=()=>{if(examActive){if(ended)reset(false);return}reset(true)};
function abandon(){if(p&&!ended&&!recorded&&(examActive||history.length||assisted||mistake))review(false)}
$("prev").onclick=()=>{if(examActive&&!ended)return;if(idx>0){abandon();idx--;reset()}};$("next").onclick=()=>{if(p&&ended){idx=(idx+1)%list.length;reset()}};$("skip").onclick=()=>{if(p&&!ended){review(false);idx=(idx+1)%list.length;reset()}};
for(let id of ["theme","difficulty","collection","mode"])$(id).onchange=()=>{if(examActive&&!ended&&p){if(id!=="mode")return;if(!confirm("Leave this unfinished examination? It will be recorded as abandoned.")){$("mode").value="exam";return}}abandon();refresh()};
$("cycle").onclick=()=>{if(examActive)return;let ids=filtered().map(a=>a.id);if(!ids.length)return;if(store.cycle&&!store.cycle.complete&&!confirm("Archive the unfinished cycle?"))return;abandon();let c=store.cycle;if(c){c.elapsed=elapsed(c);c.running=false;store.archive.push(c)}let completionMode=$("fullEnding").checked?"full":"checkpoint";let same=c&&JSON.stringify(c.ids)===JSON.stringify(ids)&&(c.completionMode||"full")===completionMode;store.cycle={ids,completionMode,results:{},started:Date.now(),elapsed:0,running:true,complete:false,number:same?c.number+1:1,target:same&&c.complete?Math.round(c.elapsed*.75):null};$("mode").value="cycle";save();refresh()};
$("pause").onclick=()=>{if(examActive)return;let c=store.cycle;if(!c||c.complete)return;if(c.running){c.elapsed=elapsed(c);c.running=false}else{c.started=Date.now();c.running=true}save();stats()};$("clear").onclick=()=>{if(examActive)return;if(confirm("Clear this module's local progress?")){store={reviews:{},cycle:null,archive:[]};save();$("mode").value="all";refresh()}};
// Catalogue links choose the next root, never resume a partial game or alter review records.
function openCourse(){
 const mode=new URLSearchParams(location.search).get("mode");
 if(window.ChessLabPuzzlePhase){try{ChessLabPuzzlePhase.configure("kpkp",positions);$("mode").value="all";list=ChessLabPuzzlePhase.queue(filtered());idx=0;reset();ChessLabPuzzlePhase.update();if(!list.length)note(ChessLabPuzzlePhase.phase==="train"?"All exercises trained. Return to Courses to Retrain.":"No trained exercises available to repeat.");return}catch(e){list=[];idx=0;reset();note("Progress unavailable: "+e.message);return}}
 if(mode==="exam"){$("mode").value="exam";refresh();return}
 if(mode==="due"){$("mode").value="due";list=filtered().filter(due).sort((a,b)=>Number(!!store.reviews[b.id])-Number(!!store.reviews[a.id]));idx=0;reset();return}
 if(mode==="continue"){list=filtered();idx=list.findIndex(a=>store.reviews[a.id]?.success!==true);if(idx<0)idx=list.findIndex(due);if(idx<0)idx=0;reset();return}
 refresh()
}

function replayAvailable(){return (!examActive||ended)&&playedFrames.length>1&&Array.from(playedFrames).every(Boolean)&&(!busy&&!pending.length)}
function refreshReplayUI(){
 $("reviewLine").disabled=replayAt>=0||!replayAvailable();
 $("replayControls").hidden=replayAt<0;
 $("feedback").hidden=replayAt>=0;
 if(replayAt<0)return;
 for(const id of replayLocks)$(id).disabled=true;
 $("step").hidden=true;
 $("replayFirst").disabled=$("replayBack").disabled=replayAt===0;
 $("replayForward").disabled=$("replayLast").disabled=replayAt===playedFrames.length-1;
 let frame=playedFrames[replayAt];
 $("replayStatus").textContent="Your played line · "+replayAt+" / "+(playedFrames.length-1)+" half-moves"+(frame.checkpoint?" · "+Completion.describe(frame.checkpoint):frame.ended?" · "+(R.terminal(frame.state,playedFrames.slice(0,replayAt+1).map(f=>f.state))?.text||"Ending reached"):frame.label?" · "+frame.label:" · Initial position")+(replayAt+1<playedFrames.length?" · Next played: "+playedFrames[replayAt+1].label:"")+(replayAssisted?" · Live attempt marked assisted.":"");
 $("alternatives").replaceChildren();
 if((!frame.ended||frame.checkpoint)&&frame.options?.length)showAlternatives(frame.options,Math.max(...frame.options.map(a=>a.v)),frame.state,false);
 else if(!frame.ended){let message=document.createElement("p");message.textContent="Verified tablebase outcomes unavailable for this position. Return to the exercise and retry the lookup."; $("alternatives").append(message)}
}
const replayLocks=["reset","hint","demo","prev","next","skip","step","continueEnding","fullEnding","retry","theme","difficulty","collection","mode","cycle","clear"];
let replaySaved=null,replayAssisted=false;
function openReplay(){
 if(replayAt>=0||!replayAvailable())return;
 replayAssisted=!ended&&!demo&&!recorded;if(replayAssisted)assisted=true;
 replaySaved={disabled:replayLocks.map(id=>$(id).disabled),table:Array.from($("alternatives").childNodes,n=>n.cloneNode(true))};
 replayAt=0;render()
}
function exitReplay(){
 if(replayAt<0)return;
 replayAt=-1;
 if(replaySaved){replayLocks.forEach((id,i)=>$(id).disabled=replaySaved.disabled[i]);$("alternatives").replaceChildren(...replaySaved.table)}
 replaySaved=null;render()
}
function seekReplay(i){if(replayAt<0)return;replayAt=Math.max(0,Math.min(playedFrames.length-1,i));render()}
$("reviewLine").onclick=openReplay;
$("replayFirst").onclick=()=>seekReplay(0);
$("replayBack").onclick=()=>seekReplay(replayAt-1);
$("replayForward").onclick=()=>seekReplay(replayAt+1);
$("replayLast").onclick=()=>seekReplay(playedFrames.length-1);
$("replayExit").onclick=exitReplay;

try{$("fullEnding").checked=sessionStorage.getItem("chesslab-full-ending")==="true"}catch{}
$("fullEnding").onchange=()=>{try{sessionStorage.setItem("chesslab-full-ending",String($("fullEnding").checked))}catch{}};
setInterval(stats,1000);save();
fetch("manifest.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("Verified corpus not yet published");return r.json()}).then(async m=>{let a=(await Promise.all(m.files.map(async f=>{let r=await fetch(f);if(!r.ok)throw Error("Missing verified corpus file");return r.json()}))).flat();if(a.length!==m.count||a.some(x=>R.parse(x.fen).t!=="w"))throw Error("Invalid training corpus");referencePolicy=m.replyPolicy||2;cacheFiles=m.cacheFiles||{};replyPolicy=m.runtimeReplyPolicy||m.replyPolicy||2;for(let id of ["black-threat","mixed-resources"])$("theme").querySelector('option[value="'+id+'"]').hidden=!a.some(x=>x.humanEvidence);positions=a;classifyDifficulty(positions);openCourse()}).catch(e=>{note(e.message+". This module will not offer unverified positions.",true);render()});

ChessLabTraining.configure({canNext:()=>!!p&&ended&&!demo&&replayAt<0&&idx+1<list.length&&!($("mode").value==="cycle"&&store.cycle?.complete),advance:()=>{$("next").click()},canSkip:()=>!!p&&!ended&&!demo&&replayAt<0&&idx+1<list.length&&!($("mode").value==="cycle"&&store.cycle?.complete),skip:()=>{review(false);idx++;reset()}});

import("../openings/board-input.mjs?v=2").then(({attachBoardDrag})=>{const index=sq=>"abcdefgh".indexOf(sq[0])+8*(Number(sq[1])-1);attachBoardDrag($("board"),{canStart:sq=>!!s&&replayAt<0&&s.t==="w"&&!busy&&!ended&&!demo&&!!choices&&!pending.length&&R.color(s.b[index(sq)])==="w",drop:(from,to)=>{selected=index(from);click(index(to))}})});
