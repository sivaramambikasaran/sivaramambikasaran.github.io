
"use strict";
const puzzleHint=ChessLabPuzzleHint.create();
const C=core(), T={P:TABLE_P,Q:TABLE_Q,R:TABLE_R}, $=id=>document.getElementById(id);
const LESSONS={"king":["King activity and key squares","Why not push the pawn immediately? A pawn cannot control the square directly in front of it. The king must create space or prevent the defender from occupying the blocking square.","For an unblocked non-rook pawn on ranks 2–4, the classic key squares lie two ranks ahead on its file and the adjacent files. For a pawn on ranks 5–6 they lie one rank ahead; the rook pawn is a special case. This assumes the usual KPK setting and legal access to the key square. Look at the defender's possible replies, not only at distance.","Try to identify the squares the attacking king needs. Compare king manoeuvres with pushing the pawn. A rook-pawn ending can remain drawn even with a far-advanced king."],"pawn":["Pawn timing and the rule of the square","Should the pawn move now, or does moving the king first preserve an essential tempo? A pawn advance is irreversible.","For an unobstructed race without king support or blocking, count the pawn's moves to promotion (including a legal initial double step) and the defending king's Chebyshev distance to an interception square. The side to move matters. In close king-and-pawn endings, calculate legal replies; the square rule alone is not sufficient.","Compare a one-square advance, an initial double advance where legal, and waiting king moves. A faster advance can still draw if it loses protection or creates stalemate."],"defence":["Drawing defence","A lone king does not need to capture the pawn immediately. It needs to prevent a forced winning promotion.","Block the pawn or deny the attacking king access to key squares; avoid moving away from the pawn unnecessarily. In rook-pawn endings, occupying the promotion corner often guarantees a draw. Watch for stalemate and unprotected promotion. These are candidate plans, not unconditional rules.","For every legal defending king move ask whether the attacking side can force a win. A move that looks passive may be the only drawing defence. Practise against optimal attacking play."],"tempo":["Tempo, opposition and zugzwang","Can changing only the side to move change a position from a win to a draw? Yes: some positions depend on who must give way.","Direct opposition is the geometry of kings separated by one square on a file or rank; the side not to move has the opposition in the elementary symmetric situation. It is a means to control access, not a universal winning rule. A reciprocal zugzwang is stronger than mere tempo sensitivity, so the exercise label does not assert reciprocal zugzwang.","Compare the same legal board with the opposite side to move. Identify what legal move concedes access or changes the pawn race. Not every tempo-sensitive position is an opposition example."]};
const DAY=86400000, key=s=>s.kind+":"+C.encode(s);
const blank=()=>({reviews:{},cycle:null,archive:[]});
let store=blank(),persist=true;
try{let raw=JSON.parse(localStorage.getItem("chesslab-v2")||"null");if(raw&&raw.reviews&&Array.isArray(raw.archive))store=raw}catch{persist=false}
let list=[],idx=0,p=null,s=null,selected=-1,flipped=false,ended=false,assisted=false,mistake=false,recorded=false,history=[],seen=new Map(),half=0,demo=false,pending=[],outcome=null,playerMoves=0;
let playedFrames=[],replayAt=-1,checkpoint=null,fullOverride=false;

const EXAM_KEY="chesslab-kpk-exams-v1";
let examActive=false,examMoves=[],examStarted=0,examReport=null,examArchive=[];
try{let a=JSON.parse(localStorage.getItem(EXAM_KEY)||"[]");if(Array.isArray(a))examArchive=a.filter(x=>x&&typeof x.id==="string"&&["finished","abandoned"].includes(x.status)).slice(-200)}catch{}
function startExamState(){
 examActive=$("mode").value==="exam";examMoves=[];examStarted=Date.now();examReport=null;
 if(examActive&&store.cycle?.running){let c=store.cycle;c.elapsed=elapsed(c);c.running=false;save()}
}
function recordExam(status,result=null){
 if(!examActive||!p||recorded)return;
 recorded=true;
 if(status==="finished")examReport=Examination.summarize((p.t?0:1),result,examMoves,Date.now()-examStarted);
 examArchive.push({id:p.id,status,date:Date.now(),...(examReport||{goal:(p.t?0:1),moves:examMoves.length,elapsed:Math.max(0,Date.now()-examStarted)})});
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
 $("hint").hidden=examActive;$("solution").hidden=examActive;
 $("hint").disabled=examActive||$("hint").disabled;$("solution").disabled=examActive||$("solution").disabled;
 for(const e of document.querySelectorAll(".completion-note"))e.hidden=examActive;
 $("fullEnding").disabled=examActive||$("fullEnding").disabled;
 $("startCycle").hidden=examActive;
 $("pause").hidden=examActive;
 $("clear").hidden=examActive;
 for(const id of ["theme","difficulty","collection"]){$(id).disabled=locked}
 if(examActive&&p){
  $("category").textContent="Examination · "+(idx+1)+"/"+list.length;
  $("objective").textContent=(p.t?0:1)===1?"White to move — win":"White to move — hold at least a draw";
  $("instruction").textContent="All legal moves are accepted. Play to a formal training game result. No hints or evaluation during play. Review your actual line after completion. A third occurrence or 100 half-moves is treated as a draw (checkmate takes precedence).";
  $("reset").disabled=locked;$("prev").disabled=locked||idx===0;
  $("skip").textContent="Abandon exam";
  if(locked)$("alternatives").replaceChildren();
 }else{$("skip").textContent="Skip"}
}

function save(){try{localStorage.setItem("chesslab-v2",JSON.stringify(store))}catch{persist=false}$("storage").textContent=persist?"Progress saved in this browser.":"Storage unavailable; progress is session-only."}
function due(a,now=Date.now()){return !store.reviews[a.id]||store.reviews[a.id].due<=now}
function elapsed(c){return c?c.elapsed+(c.running?Math.max(0,Date.now()-c.started):0):0}
function format(ms){let sec=Math.floor(ms/1000);return String(Math.floor(sec/3600)).padStart(2,"0")+":"+String(Math.floor(sec/60)%60).padStart(2,"0")+":"+String(sec%60).padStart(2,"0")}
function stats(){$("due").textContent=POSITIONS.filter(a=>due(a)).length;let c=store.cycle;$("progress").textContent=c?Object.keys(c.results).length+" / "+c.ids.length+" · "+(Object.keys(c.results).length?Math.round(100*Object.values(c.results).filter(Boolean).length/Object.keys(c.results).length)+"%":"—"):"—";$("timer").textContent=format(elapsed(c));$("pause").textContent=c&&c.running?"Pause cycle":"Resume cycle";$("pause").disabled=!c||c.complete}
function note(t,bad=false){$("feedback").textContent=t;$("feedback").classList.toggle("bad",bad)}
function review(success){if(examActive){recordExam('abandoned');return}if(recorded||!p)return;recorded=true;let old=store.reviews[p.id]||{streak:0};let streak=success?old.streak+1:0,days=success?[1,3,7,14,30,60,120][Math.min(streak-1,6)]:0;
store.reviews[p.id]={streak,due:Date.now()+(success?days*DAY:10*60000),last:Date.now(),success};
let c=store.cycle;if($("mode").value==="cycle"&&c&&!c.complete&&c.ids.includes(p.id)&&!Object.hasOwn(c.results,p.id)){c.results[p.id]=success;if(Object.keys(c.results).length===c.ids.length){c.elapsed=elapsed(c);c.running=false;c.complete=true;note("Cycle complete. Time: "+format(c.elapsed)+". First-pass accuracy: "+Math.round(100*Object.values(c.results).filter(Boolean).length/c.ids.length)+"%.")}}save();stats()}

let difficultyProfiles=new Map();
function classifyDifficulty(rows){
 difficultyProfiles=new Map(rows.map(a=>[a.id,Difficulty.fromKpk(a,C,T)]));
 for(const option of $("collection").options){
  const available=rows.some(a=>matchesCollection(a,option.value));
  option.disabled=!available;
  if(!available&&option.value!=="all")option.textContent+=" (no verified positions)";
 }
}
function matchesCollection(a,collection=$("collection").value){
 
 if(collection==="archive")return true;
 if(collection==="warmup")return ChessLabKpkCuration.isWarmup(a);
 if(ChessLabKpkCuration.isWarmup(a))return false;
 return Difficulty.matches(difficultyProfiles.get(a.id),collection,!!a.t);
}
function matchesDifficulty(a){return ($("difficulty").value==="all"||difficultyProfiles.get(a.id)?.level===$("difficulty").value)&&matchesCollection(a)}

function filters(){return POSITIONS.filter(a=>($("theme").value==="all"||a.theme===$("theme").value)&&matchesDifficulty(a))}
function refresh(){let mode=$("mode").value;list=mode==="cycle"&&store.cycle?store.cycle.ids.map(id=>POSITIONS.find(a=>a.id===id)).filter(Boolean):filters().filter(a=>mode!=="due"||due(a));idx=0;reset()}
function reset(){puzzleHint.clear();ChessLabTraining.reset();playedFrames=[];replayAt=-1;checkpoint=null;fullOverride=false;startExamState();flipped=false;p=list[idx]||null;$("difficultyEvidence").textContent=p?Difficulty.description(difficultyProfiles.get(p.id)):"";s=p?{w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind}:null;selected=-1;ended=!p;assisted=false;mistake=false;recorded=false;history=[];seen=new Map();half=0;demo=false;pending=[];outcome=null;playerMoves=0;$("promotions").hidden=true;$("step").hidden=true;$("alternatives").replaceChildren();$("history").textContent="";if(p){seen.set(key(s),1);let l=LESSONS[p.theme];$("category").textContent=p.theme+" · "+difficultyProfiles.get(p.id).level+" · "+(idx+1)+"/"+list.length;$("objective").textContent=p.t?"White to move — hold the draw":"White to move — win";$("instruction").textContent="You play White. The computer plays Black. Complete the pawn technique or play to a formal result. All outcome-preserving moves are accepted. "+p.tags.join(" · ");let article=$("lesson");article.replaceChildren();let h=document.createElement("h3");h.textContent=l[0];article.append(h);for(let t of l.slice(1)){let a=document.createElement("p");a.textContent=t;article.append(a)}note("Your turn. Select a piece and play the first move.")}else{$("category").textContent="No exercises";$("objective").textContent="No positions match this selection";$("instruction").textContent="Change filters or return to study mode.";$("lesson").replaceChildren();note("Nothing due or no matching difficulty.")}render();stats()}
// Internally the pawn always belongs to canonical White. For defensive lessons, mirror ranks and exchange colours; the learner is always actual White.
function displaySquare(a){return p&&p.t?(a^56):a}
function displaySAN(m){return p&&p.t?m.replace(/([a-h])([1-8])/g,(_,f,r)=>f+(9-Number(r))):m}
function displayFEN(s,clock=half,plies=history.length){let f=C.fen(s).split(" ");if(p&&p.t){f[0]=f[0].split("/").reverse().join("/").replace(/[kqrbnpKQRBNP]/g,c=>c===c.toUpperCase()?c.toLowerCase():c.toUpperCase());f[1]=f[1]==="w"?"b":"w"}f[4]=String(clock);f[5]=String(1+Math.floor(plies/2));return f.join(" ")}
function render(){queueMicrotask(()=>ChessLabTraining.sync());if(s&&!demo&&replayAt<0)playedFrames[history.length]={state:{...s},clock:half,ended,outcome,checkpoint,examOptions:examActive&&!ended?examOptions().map(({uci,san,v})=>({uci,san,v})):null,label:history.at(-1)||""};const frame=replayAt>=0?playedFrames[replayAt]:null,view=frame?.state||s,viewHistory=frame?playedFrames.slice(1,replayAt+1).map(x=>x.label):history;let b=$("board");b.replaceChildren();let ms=!frame&&s&&!ended&&!demo&&s.t===p.t?C.legal(s):[];for(let i=0;i<64;i++){let visual=flipped?(i>>3)*8+7-i%8:(7-(i>>3))*8+i%8,a=displaySquare(visual),pc=view?(a===view.w?"K":a===view.b?"k":a===view.p?view.kind:""):"",btn=document.createElement("button");if(p&&p.t&&pc)pc=pc===pc.toUpperCase()?pc.toLowerCase():pc.toUpperCase();btn.className="sq "+((C.x(visual)+C.y(visual))%2?"light":"dark")+(pc&&pc===pc.toLowerCase()?" black":" white")+(!frame&&selected===a?" selected":"")+(ms.some(m=>m.f===selected&&m.to===a)?" target":"");btn.dataset.square=C.square(visual);btn.setAttribute("aria-label",C.square(visual)+(pc?" "+pc:""));if(pc){const img=document.createElement("img");img.className="piece-art";img.alt="";img.draggable=false;img.src=ChessLabAppearance.piece((pc===pc.toUpperCase()?"w":"b")+pc.toUpperCase(),"pieces/"+(pc===pc.toUpperCase()?"w":"b")+pc.toUpperCase()+".svg");btn.append(img);}btn.disabled=!!frame||!s||ended||demo;if(i%8===0){let t=document.createElement("span");t.className="coord";t.textContent=C.y(visual)+1;btn.append(t)}if(i>=56){let t=document.createElement("span");t.className="coord file";t.textContent=C.square(visual)[0];btn.append(t)}btn.onclick=()=>click(a);b.append(btn)}
$("fen").textContent=view?displayFEN(view,frame?frame.clock:half,viewHistory.length):"";$("history").textContent=viewHistory.map((m,i)=>{let ply=i,n=Math.floor(ply/2)+1;return (ply%2===0?n+". ":"")+m}).join(" ");$("moveCount").textContent=frame?replayAt+" / "+(playedFrames.length-1)+" half-moves":playerMoves+" player move"+(playerMoves===1?"":"s")+" · "+history.length+" half-moves";$("turnState").textContent=frame?"Reviewing your line · "+(frame.checkpoint?"Training checkpoint":frame.ended?"Ending reached":view.t===p.t?"White to move":"Black to move"):!p?"No exercise":ended?(checkpoint?"Training objective completed":demo?"Demonstration finished":outcome===(p.t?"draw":"win")?"Exercise finished":"Objective not reached"):demo?"Solution demonstration":s.t===p.t?"Your turn":"Computer’s turn";$("prev").disabled=idx===0;$("next").disabled=!list.length||!ended;$("skip").disabled=!p||ended;$("hint").disabled=!s||ended||demo;if(window.ChessLabPuzzlePhase){const active=!!s&&!frame&&!ended&&!demo&&!examActive&&s.t===p.t&&!pending.length;puzzleHint.draw(b,active);puzzleHint.button($("hint"),active)}$("solution").disabled=!p;$("reset").disabled=!p;$("step").hidden=!demo||ended;$("continueEnding").hidden=!checkpoint||replayAt>=0||($("mode").value==="cycle"&&!!store.cycle&&!store.cycle.complete);$("fullEnding").disabled=replayAt>=0||($("mode").value==="cycle"&&!!store.cycle&&!store.cycle.complete);$("fullEnding").title=$("mode").value==="cycle"&&store.cycle&&!store.cycle.complete?"Cycle completion mode is fixed: "+(store.cycle.completionMode||"full"):"Choose full endings for practice and future cycles.";examUI();refreshReplayUI()}
function showAlternatives(position=s,terminal=ended){let el=$("alternatives");el.replaceChildren();if(!position||terminal)return;for(let m of C.legal(position)){let row=document.createElement("div"),a=document.createElement("span"),b=document.createElement("span");a.textContent=displaySAN(C.san(position,m));let win=C.score(m.s,T)>1;b.textContent=win?(p.t?"Black wins":"White wins"):"Draw";b.className=win===(C.score(position,T)>1)?"correct":"incorrect";row.append(a,b);el.append(row)}}
function finish(result,desc){checkpoint=null;ended=true;outcome=result;pending=[];$("promotions").hidden=true;if(examActive){recordExam("finished",result==="draw"?0:p.t?-1:1);note(desc+" Examination complete. See the report.");render();ChessLabTraining.completed();return}let success=result===(p.t?"draw":"win");note((demo?"Demonstration finished. ":success?"Exercise complete! ":"Objective not reached. ")+desc+(demo?"":success?(assisted||mistake?" Completed with assistance or mistakes; scheduled for review.":" All required moves played successfully."):" Try the exercise again."),!demo&&!success);if(!demo){if(!recorded)window.ChessLabPuzzlePhase?.record(p,success,!assisted&&!mistake);review(!assisted&&!mistake&&success)}render();ChessLabTraining.completed()}
function fullEndingRequired(){
 const c=store.cycle;
 return examActive||fullOverride||($("mode").value==="cycle"&&c&&!c.complete?c.completionMode!=="checkpoint":$("fullEnding").checked)
}
function maybeCheckpoint(){
 const c=Completion.fromKpk(C,T,s,p,{played:history.length,terminal:ended,full:fullEndingRequired()});
 if(!c)return false;
 checkpoint=c;ended=true;outcome="win";selected=-1;pending=[];
 showAlternatives(s,false);note(($("mode").value==="cycle"&&store.cycle&&!store.cycle.complete?Completion.describe(c).replace(" You may continue the full ending."," Full continuation is available outside the active timed cycle."):Completion.describe(c))+(demo?"":assisted||mistake?" Scheduled for review.":" Exercise complete!"));if(!demo){if(!recorded)window.ChessLabPuzzlePhase?.record(p,true,!assisted&&!mistake);review(!assisted&&!mistake)}render();ChessLabTraining.completed();return true
}
$("continueEnding").onclick=()=>{
 if(!checkpoint||replayAt>=0||($("mode").value==="cycle"&&store.cycle&&!store.cycle.complete))return;
 checkpoint=null;fullOverride=true;ended=false;outcome=null;
 $("alternatives").replaceChildren();if(demo)showAlternatives();
 note("Continuing to the formal game result. Your recorded exercise result is unchanged.");render()
};
function play(m){puzzleHint.clear();let old=s;history.push(displaySAN(C.san(s,m)));half=(old.kind==="P"&&m.f===old.p)||!m.s?0:half+1;
if(!m.s){s={...old,b:m.to,p:-1,t:0};finish("draw","Draw: the last pawn or piece has been captured.");return}
s=m.s;selected=-1;if(["B","N"].includes(s.kind)){finish("draw","Draw: insufficient mating material.");return}
let ms=C.legal(s);if(!ms.length){let mate=C.checked(s);finish(mate?"win":"draw",mate?(p.t?"Checkmate. Black wins.":"Checkmate. White wins."):"Stalemate. Draw.");return}
let k=key(s),n=(seen.get(k)||0)+1;seen.set(k,n);if(n>=3||half>=100){finish("draw",n>=3?"Draw claimed by threefold repetition.":"Draw claimed by the fifty-move rule.");return}
if(maybeCheckpoint())return;
render()}

function examOptions(){return Examination.kpkOptions(C,T,s,p.t,half,seen).map(a=>({...a,san:displaySAN(a.san)}))}
function examReply(){return Examination.kpkReply(C,T,s,p.t,half,seen,p.replyPolicy)}
function move(m){if(replayAt>=0||ended||!s)return;$("alternatives").replaceChildren();let good=(C.score(m.s,T)>1)===(p.t===0);
if(examActive){examMoves.push(Examination.decision(history.length+1,displaySAN(C.san(s,m)),examOptions(),m.uci));}else if(!good){mistake=true;selected=-1;note(displaySAN(C.san(s,m))+(p.t?" loses the draw. You can no longer hold. Reconsider.":" gives up the winning advantage. Reconsider."),true);render();return}
let label=displaySAN(C.san(s,m));playerMoves++;play(m);if(!ended){let reply=examActive?examReply():(p.replyPolicy===7?C.challenge7:C.challenge)(s,T,seen);if(reply){let name=displaySAN(C.san(s,reply));play(reply);if(!ended)note((examActive?label:"Correct: "+label)+". Computer replies "+name+". Your turn again.")}}
}
function click(a){if(replayAt>=0||!s||ended||demo||pending.length||s.t!==p.t)return;let own=s.t?a===s.b:a===s.w||a===s.p;if(own){selected=selected===a?-1:a;render();return}let choices=C.legal(s).filter(m=>m.f===selected&&m.to===a);if(choices.length>1){pending=choices;$("promotions").hidden=false;refreshReplayUI();return}if(choices.length===1)move(choices[0]);else note("Select a highlighted legal move.",true)}
document.querySelectorAll("[data-promo]").forEach(b=>b.onclick=()=>{let m=pending.find(m=>m.promo===b.dataset.promo);pending=[];$("promotions").hidden=true;if(m)move(m)});$("cancelPromotion").onclick=()=>{pending=[];$("promotions").hidden=true;refreshReplayUI()};
$("hint").onclick=()=>{if(examActive||!s||ended||demo||replayAt>=0||s.t!==p.t||pending.length)return;let m=C.best(s,T);if(window.ChessLabPuzzlePhase){if(!m||(C.score(m.s,T)>1)!==(p.t===0))return;const u=C.square(displaySquare(m.f))+C.square(displaySquare(m.to))+(m.promo||"").toLowerCase();if(!puzzleHint.reveal(u))return;assisted=true;selected=-1;$("alternatives").replaceChildren();note(puzzleHint.level===1?"Consider the highlighted piece.":"Follow the arrow."+(u[4]?" Promote to "+({q:"queen",r:"rook",b:"bishop",n:"knight"}[u[4]])+".":""));render();return}assisted=true;if(m)note("Consider moving the "+(m.f===s.p?(s.kind==="P"?"pawn":"promoted piece"):"king")+". Compare the outcome of alternatives.");showAlternatives()};
$("solution").onclick=()=>{if(examActive||!p||replayAt>=0)return;let wasRecorded=recorded,actual=playedFrames;reset();playedFrames=actual;assisted=true;recorded=wasRecorded;if(!recorded)review(false);demo=true;note("Demonstration: advance through an optimal line to its conclusion.");showAlternatives();render()};
$("step").onclick=()=>{if(!demo||ended)return;let m=s.t===p.t?C.best(s,T):(p.replyPolicy===7?C.challenge7:C.challenge)(s,T,seen);if(m){let label=displaySAN(C.san(s,m));play(m);if(!checkpoint)showAlternatives();if(!ended)note("Demonstration: "+label)}};
$("reset").onclick=()=>{if(examActive){if(ended)reset();return}let a=assisted,m=mistake,r=recorded;reset();assisted=a;mistake=m;recorded=r};
$("flip").onclick=()=>{flipped=!flipped;render()};function abandon(){if(p&&!ended&&!recorded&&(examActive||history.length||assisted||mistake))review(false)}$("prev").onclick=()=>{if(examActive&&!ended)return;if(idx>0){if(!ended&&history.length&&!confirm("Leave this unfinished exercise? It will not count as solved."))return;abandon();idx--;reset()}};$("next").onclick=()=>{if(!list.length||!ended)return;idx=(idx+1)%list.length;reset()};$("skip").onclick=()=>{if(!p||ended)return;review(false);idx=(idx+1)%list.length;reset()};
for(let id of ["theme","difficulty","collection","mode"])$(id).onchange=()=>{if(examActive&&!ended&&p){if(id!=="mode")return;if(!confirm("Leave this unfinished examination? It will be recorded as abandoned.")){$("mode").value="exam";return}}abandon();refresh()};
$("startCycle").onclick=()=>{if(examActive)return;let ids=filters().map(a=>a.id);if(store.cycle&&!store.cycle.complete&&!confirm("Archive this unfinished cycle and start a new one?"))return;if(!ids.length)return;if(store.cycle){let c=store.cycle;c.elapsed=elapsed(c);c.running=false;store.archive.push(c)}let old=store.cycle;let completionMode=$("fullEnding").checked?"full":"checkpoint";let same=old&&JSON.stringify(old.ids)===JSON.stringify(ids)&&(old.completionMode||"full")===completionMode;store.cycle={ids,completionMode,results:{},started:Date.now(),elapsed:0,running:true,complete:false,number:same?old.number+1:1,target:same&&old.complete?Math.max(1000,Math.round(old.elapsed*.75)):null};$("mode").value="cycle";save();refresh();note("Cycle "+store.cycle.number+" started."+(store.cycle.target?" Target: "+format(store.cycle.target):""));};
$("pause").onclick=()=>{if(examActive)return;let c=store.cycle;if(!c||c.complete)return;if(c.running){c.elapsed=elapsed(c);c.running=false}else{c.started=Date.now();c.running=true}save();stats()};
$("clear").onclick=()=>{if(examActive)return;if(confirm("Clear all ChessLab v0.2 progress in this browser?")){store=blank();$("mode").value="all";save();refresh()}};
// Catalogue links are read only at initial entry; ordinary filter changes retain their behaviour.
function openCourse(){
 const query=new URLSearchParams(location.search),mode=query.get("mode");
 if(!window.ChessLabPuzzlePhase&&["archive","warmup"].includes(query.get("collection")))$("collection").value=query.get("collection");
 if(window.ChessLabPuzzlePhase){try{ChessLabPuzzlePhase.configure("kpk",ChessLabKpkCuration.active(POSITIONS));$("mode").value="all";list=ChessLabPuzzlePhase.queue(filters());idx=0;reset();ChessLabPuzzlePhase.update();if(!list.length)note(ChessLabPuzzlePhase.phase==="train"?"All exercises trained. Return to Courses to Retrain.":"No trained exercises available to repeat.");return}catch(e){list=[];idx=0;reset();note("Progress unavailable: "+e.message);return}}
 if(mode==="exam"){$("mode").value="exam";refresh();return}
 if(mode==="due"){$("mode").value="due";list=filters().filter(a=>due(a)).sort((a,b)=>Number(!!store.reviews[b.id])-Number(!!store.reviews[a.id]));idx=0;reset();return}
 if(mode==="continue"){list=filters();idx=list.findIndex(a=>store.reviews[a.id]?.success!==true);if(idx<0)idx=list.findIndex(a=>due(a));if(idx<0)idx=0;reset();return}
 refresh()
}

function replayAvailable(){return (!examActive||ended)&&playedFrames.length>1&&Array.from(playedFrames).every(Boolean)&&(!pending.length)}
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
 $("replayStatus").textContent="Your played line · "+replayAt+" / "+(playedFrames.length-1)+" half-moves"+(frame.checkpoint?" · "+Completion.describe(frame.checkpoint):frame.ended?" · "+(frame.outcome==="draw"?"Draw":p.t?"Black wins":"White wins"):frame.label?" · "+frame.label:" · Initial position")+(replayAt+1<playedFrames.length?" · Next played: "+playedFrames[replayAt+1].label:"")+(replayAssisted?" · Live attempt marked assisted.":"");
 if(examActive&&frame.examOptions){
  const el=$("alternatives");el.replaceChildren();let best=(frame.state.t===p.t?Math.max:Math.min)(...frame.examOptions.map(a=>a.v));
  for(const a of frame.examOptions){let row=document.createElement("div"),l=document.createElement("span"),v=document.createElement("span");l.textContent=a.san;v.textContent=a.v===1?"White wins":a.v===0?"Draw":"Black wins";v.className=a.v===best?"correct":"incorrect";row.append(l,v);el.append(row)}
 }else showAlternatives(frame.state,frame.ended&&!frame.checkpoint);
}
const replayLocks=["reset","hint","solution","prev","next","skip","step","continueEnding","fullEnding","theme","difficulty","collection","mode","startCycle","clear"];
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
classifyDifficulty(POSITIONS);setInterval(stats,1000);save();openCourse();

ChessLabTraining.configure({canNext:()=>!!p&&ended&&!demo&&replayAt<0&&idx+1<list.length&&!($("mode").value==="cycle"&&store.cycle?.complete),advance:()=>{$("next").click()},canSkip:()=>!!p&&!ended&&!demo&&replayAt<0&&idx+1<list.length&&!($("mode").value==="cycle"&&store.cycle?.complete),skip:()=>{review(false);idx++;reset()}});

// Shared pointer input uses the existing legal move handler and defensive coordinate transform.
import("../openings/board-input.mjs?v=2").then(({attachBoardDrag})=>{const index=sq=>"abcdefgh".indexOf(sq[0])+8*(Number(sq[1])-1);const at=sq=>displaySquare(index(sq));attachBoardDrag($("board"),{canStart:sq=>{if(replayAt>=0||!s||!p||ended||demo||pending.length||s.t!==p.t)return false;const a=at(sq);return s.t?a===s.b:a===s.w||a===s.p},drop:(from,to)=>{selected=at(from);click(at(to))}})});
