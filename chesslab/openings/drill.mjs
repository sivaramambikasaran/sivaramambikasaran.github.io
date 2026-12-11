import {readCourses,locate,flatten,courseGraph} from "./repertoire-courses.mjs";
import {OPENINGS,rootPath} from "./opening-roots.mjs";
import {PILOT,STORAGE,STUDY_STORAGE,loadGraph,loadStudy,makeGame,legal} from "./model.mjs";
import {DrillSession,DRILL_STORAGE,readDrillHistory} from "./drill-core.mjs";
import {attachBoardDrag} from "./board-input.mjs?v=1";
const $=id=>document.getElementById(id);let named=null,namedCourse=null;let session=null,selected="",pending=[],timer=null,recorded=false,history=[];
try{history=readDrillHistory(localStorage.getItem(DRILL_STORAGE))}catch{}
function status(t){$("drill-status").textContent=t}
function showHistory(){
 const p=$("drill-history");p.textContent=history.slice(-12).reverse().map(a=>a.mode+" · "+a.color+" · "+a.outcome+" · "+a.decisions+" recalled decisions").join("\n")||"No completed attempts.";p.style.whiteSpace="pre-line"
}
function render(){
 const g=session?.game||makeGame(rootPath($("drill-root").value)),black=(session?.color||$("drill-color").value)==="black",board=$("board");board.dataset.orientation=black?"black":"white";board.setAttribute("aria-label","Repertoire chessboard, "+(black?"black":"white")+" at bottom");$("drill-side").textContent="Training as "+(black?"Black":"White");ChessLabTraining.sync();
 const targets=selected&&session&&!session.outcome&&session.owner?[...legal(g).values()].filter(m=>m.from===selected).map(m=>m.to):[];
 for(let i=0;i<64;i++){
  const r=black?1+Math.floor(i/8):8-Math.floor(i/8),f=black?7-i%8:i%8,sq="abcdefgh"[f]+r,p=g.get(sq);
  let b=board.children[i];if(!b){b=document.createElement("button");b.onclick=()=>click(b.dataset.square);board.append(b)}
  b.dataset.square=sq;b.className=((8-r+f)%2?"dark":"light")+(sq===selected?" selected":"")+(targets.includes(sq)?" target":"");
  b.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));b.disabled=!session||!!session.outcome||!session.owner;
  let img=b.querySelector("img");if(p){if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.append(img)}const src=ChessLabAppearance.piece(p.color+p.type.toUpperCase(),"../v02/pieces/"+p.color+p.type.toUpperCase()+".svg");if(img.getAttribute("src")!==src)img.src=src}else if(img)img.remove()
 }
 $("drill-turn").textContent=session?(session.outcome?"Drill complete":g.turn()==="w"?"White to move":"Black to move"):"Ready";
 $("drill-hint").hidden=session?.mode==="exam";$("drill-hint").disabled=!session||!!session.outcome||!session.owner;
 $("drill-abandon").disabled=!session||!!session.outcome
}
function finish(){
 if(!session?.outcome||recorded)return;
 recorded=true;const a=session.report();history=[...history,{...a,...(named?{courseId:namedCourse.id,variationId:named.v.id}:{}),time:new Date().toISOString()}].slice(-200);
 let saved=true;try{localStorage.setItem(DRILL_STORAGE,JSON.stringify(history))}catch{saved=false}
 const d=a.firstDeviation;
 $("drill-report").textContent="Result: "+a.outcome+". Recalled decisions: "+a.decisions+". Deviations: "+a.errors+". "+(a.assisted?"Assisted. ":"")+(a.success?"Unassisted recall success. ":a.outcome==="coverage gap"?"Incomplete saved line; not graded as learner failure. ":"")+(d?"First deviation: "+d.played+". Saved alternatives: "+d.expected.join(", ")+". ":"")+(saved?"":"Attempt saved only for this session.");
 status("Drill complete.");showHistory();render();if(saved&&a.outcome!=="coverage gap")ChessLabTraining.completed()
}
function advance(){
 render();if(!session)return;if(session.check()){finish();return}
 if(session.owner){status("Your move.");return}
 status("Opponent's saved reply.");timer=setTimeout(()=>{timer=null;if(!session||session.outcome)return;try{const san=session.opponent();status("Opponent played "+san);advance()}catch(e){status(e.message)}},0)
}
function choose(u){
 if(!session||session.outcome||!session.owner)return;
 try{selected="";pending=[];$("drill-promote").hidden=true;const ok=session.learner(u);if(!ok&&!session.outcome){status("That legal move is not in your saved repertoire. Try again.");render();return}advance()}catch(e){status(e.message)}
}
function click(sq){
 if(!session||session.outcome||!session.owner||pending.length)return;
 const p=session.game.get(sq);if(p?.color===session.game.turn()){selected=selected===sq?"":sq;render();return}
 const choices=[...legal(session.game)].filter(([,m])=>m.from===selected&&m.to===sq).map(([u])=>u);
 if(choices.length===1)choose(choices[0]);else if(choices.length>1){pending=choices;$("drill-promote").hidden=false}else status("Choose a legal destination.")
}
$("drill-start").onclick=()=>{ChessLabTraining.reset();
 clearTimeout(timer);session=null;selected="";pending=[];recorded=false;$("drill-promote").hidden=true;$("drill-report").textContent="";
 try{if(named){const {graph,study}=courseGraph(namedCourse);session=new DrillSession(graph,study,namedCourse.color,[],$("drill-mode").value,history,named.v.path)}else session=new DrillSession(loadGraph(localStorage.getItem(STORAGE)),loadStudy(localStorage.getItem(STUDY_STORAGE)),$("drill-color").value,rootPath($("drill-root").value),$("drill-mode").value,history);advance()}catch(e){status("Could not start: "+e.message);render()}
};
$("drill-hint").onclick=()=>{try{status("Saved alternatives: "+session.hint().join(", "))}catch(e){status(e.message)}};
$("drill-confirm").onclick=()=>{const u=pending.find(u=>u.endsWith($("drill-piece").value));if(u)choose(u)};
$("drill-cancel").onclick=()=>{pending=[];$("drill-promote").hidden=true};
$("drill-abandon").onclick=()=>{ChessLabTraining.reset();clearTimeout(timer);session=null;selected="";pending=[];$("drill-promote").hidden=true;$("drill-report").textContent="Abandoned without recording a result.";status("Start a new drill when ready.");render()};
for(const r of OPENINGS)if(r.id!=="pilot")$("drill-root").append(new Option(r.name+" · "+r.eco,r.id));
const requested=new URLSearchParams(location.search);for(const [id,key,allowed] of [["drill-color","color",["white","black"]],["drill-root","root",["start",...OPENINGS.map(r=>r.id)]],["drill-mode","mode",["practice","exam"]]])if(allowed.includes(requested.get(key)))$(id).value=requested.get(key);
if(requested.has("course")){try{namedCourse=locate(readCourses(),requested.get("course"));named=flatten(namedCourse).find(x=>x.v.id===requested.get("variation"));if(!named)throw Error("Choose a named variation");$("drill-color").value=namedCourse.color;$("drill-root").value="start";$("drill-color").disabled=$("drill-root").disabled=true;$("drill-course").hidden=false;$("drill-course").href="course.html?course="+encodeURIComponent(namedCourse.id);$("drill-name").textContent=[named.ch?.name,named.s?.name,named.v.name].filter(Boolean).join(" / ")}catch(e){status(e.message);$("drill-start").disabled=true}}
attachBoardDrag($("board"),{canStart:sq=>!!session&&!session.outcome&&session.owner&&!pending.length&&session.game.get(sq)?.color===session.game.turn(),drop:(from,to)=>{selected=from;click(to)}});
render();showHistory();
$("drill-color").onchange=()=>{if(!session||session.outcome)render()};$("drill-root").onchange=()=>{if(!session||session.outcome)render()};
function nextNamed(){if(!named||!namedCourse)return null;const all=flatten(namedCourse),i=all.findIndex(x=>x.v.id===named.v.id);return i>=0?all[i+1]||null:null}
function nextTrainingItem(){const n=nextNamed();if(!n)return;named=n;$("drill-name").textContent=[n.ch?.name,n.s?.name,n.v.name].filter(Boolean).join(" / ");const q=new URLSearchParams(location.search);if(n.ch)q.set("chapter",n.ch.id);else q.delete("chapter");if(n.s)q.set("section",n.s.id);else q.delete("section");q.set("variation",n.v.id);q.set("mode",$("drill-mode").value);historyReplace(q);$("drill-start").click()}
ChessLabTraining.configure({canNext:()=>!!session?.outcome&&recorded&&!!nextNamed(),advance:nextTrainingItem,canSkip:()=>!!session&&!session.outcome&&!!nextNamed(),skip:()=>{$("drill-abandon").click();nextTrainingItem()}});

function historyReplace(q){try{window.history.replaceState(null,"",location.pathname+"?"+q)}catch{}}

