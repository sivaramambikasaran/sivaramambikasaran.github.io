import {Chess} from "../openings/vendor/chess.mjs";
import {bookItems,repertoireItems,selectedCourse} from "./line-items.mjs";
import {flashcards,record,summary,shuffled} from "./flashcard-items.mjs";
import {showArrow} from "./arrow.mjs";
import {attachBoardDrag} from "../openings/board-input.mjs?v=2";
import {BookEvaluator} from "./book-evaluation.mjs";
const $=id=>document.getElementById(id),q=new URLSearchParams(location.search),engine=new BookEvaluator();
let scope,cards=[],queue=[],idx=0,card,g,selected="",pending=[],done=true,busy=false,errors=0,hint=0,finished=0,cleanCount=0,epoch=0,ctrl;
const note=t=>$("status").textContent=t,uci=m=>m.from+m.to+(m.promotion||""),names={q:"queen",r:"rook",b:"bishop",n:"knight"};
function progress(){try{const s=summary(scope,cards);$("summary").textContent=finished+"/"+queue.length+" this round · "+cleanCount+" first-pass correct · "+s.correct+"/"+s.total+" latest unaided correct"}catch(e){$("summary").textContent=finished+"/"+queue.length+" this round · progress unavailable"}}
function render(){
 const b=$("board");if(!g){b.hidden=true;$("hint").hidden=true;ChessLabTraining.sync();return}
 b.hidden=false;const black=card.side==="b",active=!done&&!busy;
 b.dataset.fen=g.fen();b.dataset.orientation=black?"black":"white";b.setAttribute("aria-label","Chessboard, "+(black?"Black":"White")+" at bottom");
 const targets=active&&selected?g.moves({verbose:true}).filter(m=>m.from===selected).map(m=>m.to):[];
 for(let i=0;i<64;i++){
  const row=i>>3,col=i%8,sq="abcdefgh"[black?7-col:col]+(black?row+1:8-row),p=g.get(sq);
  let n=b.children[i];if(!n){n=document.createElement("button");n.type="button";n.onclick=()=>click(n.dataset.square);b.append(n)}
  n.dataset.square=sq;n.className=((row+col)%2?"dark":"light")+(selected===sq?" selected":"")+(targets.includes(sq)?" target":"")+(active&&hint&&card.moves[0].uci.slice(0,2)===sq?" hint-source":"");
  n.disabled=!active;n.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));let img=n.querySelector("img");if(p){const code=p.color+p.type.toUpperCase();if(!img){img=document.createElement("img");img.alt="";img.draggable=false;n.append(img)}const src=ChessLabAppearance.piece(code,"../v02/pieces/"+code+".svg");if(img.getAttribute("src")!==src)img.src=src}else img?.remove()
 }
 showArrow(b,active&&hint===2?card.moves[0].uci:null,black);
 $("hint").hidden=done;$("hint").disabled=!active||hint===2||!!pending.length;$("hint").textContent=hint===0?"Hint":hint===1?"Show move":"Move shown";
 ChessLabTraining.sync()
}
function save(clean){try{record(scope,card,clean)}catch{}finished++;cleanCount+=Number(clean);progress()}
function finish(u){done=true;busy=false;selected="";pending=[];$("promotion").hidden=true;const clean=!errors&&!hint;g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]});save(clean);$("answer").hidden=false;$("moves").textContent="Accepted moves: "+card.moves.map(m=>m.san).join(", ");$("sources").textContent=card.sources.map(s=>s.title+" (ply "+(s.ply+1)+")").join(" · ");note(clean?"Correct!":"Correct — assisted or after a retry.") ;render();if(idx+1===queue.length)note((clean?"Correct! ":"Correct — assisted or after a retry. ")+"Round complete. Start a new round to review.");ChessLabTraining.completed()}
async function choose(u){
 if(done||busy)return;selected="";pending=[];$("promotion").hidden=true;
 if(card.moves.some(m=>m.uci===u)){finish(u);return}
 errors++;busy=true;const at=epoch;ctrl=new AbortController();note("Checking this alternative…");render();
 try{let unknown=false,good=false;for(const m of card.moves){const result=await engine.compare(g.fen(),m.uci,u,{signal:ctrl.signal});if(at!==epoch)return;if(result==="good"){good=true;break}if(result==="unknown")unknown=true}
 if(at!==epoch)return;note(good?"Good move, but not a saved move here. Try to recall the book or repertoire move.":unknown?"Move quality is uncertain. Try the saved move.":"Inferior to the saved moves. Reconsider the position.")
 }catch(e){if(at===epoch)note("Analysis unavailable. Try the saved move.")}finally{if(at===epoch){busy=false;render()}}
}
function click(sq){if(!g||done||busy||pending.length)return;if(g.get(sq)?.color===card.side){selected=selected===sq?"":sq;render();return}const choices=g.moves({verbose:true}).filter(m=>m.from===selected&&m.to===sq).map(uci);if(choices.length===1)choose(choices[0]);else if(choices.length>1){pending=choices;$("promotion").hidden=false;$("hint").disabled=true}}
function begin(){ChessLabTraining.reset();ctrl?.abort();epoch++;card=queue[idx];done=!card;busy=false;selected="";pending=[];errors=hint=0;$("promotion").hidden=true;$("answer").hidden=true;
 if(!card){g=null;showArrow($("board"),null,false);note("No decision positions in this selection.");render();progress();return}
 g=new Chess(card.fen);note((card.side==="w"?"White":"Black")+" to move — find the saved move.");progress();render()
}
function newRound(){queue=shuffled(cards);idx=finished=cleanCount=0;begin()}
function next(){idx++;begin()}
function skip(){if(!done&&!busy){save(false);if(idx+1<queue.length)next();else{done=true;note("Round complete. Start a new round to review.");render()}}}
$("reshuffle").onclick=newRound;
$("hint").onclick=()=>{if(done||busy||pending.length||hint===2)return;hint++;selected="";const u=card.moves[0].uci;note(hint===1?"Consider the highlighted piece.":"Follow the arrow."+(u[4]?" Promote to "+names[u[4]]+".":""));render()};
$("promote").onclick=()=>{const u=pending.find(x=>x.endsWith($("piece").value));if(u)choose(u)};
$("cancel").onclick=()=>{pending=[];$("promotion").hidden=true;render()};
attachBoardDrag($("board"),{canStart:sq=>!!g&&!done&&!busy&&!pending.length&&g.get(sq)?.color===card.side,drop:(from,to)=>{selected=from;click(to)}});
ChessLabTraining.configure({canNext:()=>done&&idx+1<queue.length,advance:next,canSkip:()=>!done&&!busy,skip});
function labelToolbar(){const n=document.querySelector(".cl-next-item"),s=document.querySelector(".cl-skip-item");if(n)n.textContent="Next card";if(s)s.textContent="Skip card"}
document.addEventListener("DOMContentLoaded",labelToolbar,{once:true});labelToolbar();
try{
 let items;
 if(q.has("course")){const c=selectedCourse(q.get("course"));scope="repertoire:"+c.id;items=repertoireItems(c);$("title").textContent="Flashcards · "+c.name;$("contents").href="../openings/course.html?course="+encodeURIComponent(c.id);for(const [param,key] of [["chapter","chapterId"],["section","sectionId"],["variation","id"]])if(q.has(param))items=items.filter(x=>x[key]===q.get(param))}
 else{const n=Number(q.get("chapter")||1);if(![1,2,3].includes(n))throw Error("Unknown chapter");scope="capablanca:"+n;items=await bookItems(n);$("title").textContent="Flashcards · Chapter "+["","I","II","III"][n];$("contents").href="../classics/capablanca/course.html"}
 cards=flashcards(items);newRound()
}catch(e){g=null;note(e.message);render()}
window.addEventListener("pagehide",()=>{epoch++;ctrl?.abort();engine.dispose()});
