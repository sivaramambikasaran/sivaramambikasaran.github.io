import {Chess} from "../../openings/vendor/chess.mjs";
import {attachBoardDrag} from "../../openings/board-input.mjs?v=2";
import {PositionEngine,uci} from "./engine-assessment.mjs?v=1";
const $=id=>document.getElementById(id),engine=new PositionEngine();
let data=[],r,g,root,selected="",pending=[],played=null,done=true,busy=false,failed=false,mode="practice",depth=14,hinted=false,epoch=0,ctrl=null,viewRoot=false;
function render(){queueMicrotask(()=>ChessLabTraining.sync());
 if(!g)return;const board=$("board"),view=viewRoot?new Chess(root):g,can=!done&&!busy&&!failed&&g.turn()===r.side;
 board.dataset.fen=view.fen();
 const targets=can&&selected?g.moves({verbose:true}).filter(m=>m.from===selected).map(m=>m.to):[];
 for(let i=0;i<64;i++){const sq="abcdefgh"[i%8]+(8-Math.floor(i/8)),p=view.get(sq);let b=board.children[i];if(!b){b=document.createElement("button");b.type="button";b.dataset.square=sq;b.onclick=()=>click(sq);board.append(b)}
 const cls=((Math.floor(i/8)+i%8)%2?"dark":"light")+(can&&sq===selected?" selected":"")+(targets.includes(sq)?" target":"");if(b.className!==cls)b.className=cls;b.disabled=!can;b.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));let img=b.querySelector("img");if(p){const code=p.color+p.type.toUpperCase(),src=ChessLabAppearance.piece(code,"../../v02/pieces/"+code+".svg");if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.append(img)}if(img.getAttribute("src")!==src)img.src=src}else img?.remove()}
 $("turn").textContent=done?"Attempt finished":busy?"Engine analysing":failed?"Analysis paused":"Your turn — "+(r.side==="w"?"White":"Black");
 $("hint").hidden=mode==="exam";$("hint").disabled=!can;$("retry").hidden=!failed;$("abort").hidden=!busy;$("review-root").hidden=$("review-move").hidden=!done||!played;$("example").disabled=$("mode").disabled=$("depth").disabled=!done&&mode==="exam";
}
function begin(skip=false){ChessLabTraining.reset();if(!data.length)return;if(!done&&mode==="exam"&&skip!==true&&!confirm("Abandon current assessment?"))return;ctrl?.abort();epoch++;r=data.find(x=>x.id===$("example").value);root=r.root;g=new Chess(root);mode=$("mode").value;depth=Number($("depth").value);selected="";pending=[];played=null;done=busy=failed=hinted=viewRoot=false;$("promotion").hidden=true;$("title").textContent="Example "+r.example+" — "+r.title;$("lesson").textContent=r.lesson;$("lesson").hidden=mode==="exam";$("report").textContent=$("pv").textContent="";$("status").textContent="Choose a move. All legal choices can be assessed.";render()}
function click(sq){if(done||busy||failed||pending.length)return;if(g.get(sq)?.color===r.side){selected=selected===sq?"":sq;render();return}const m=g.moves({verbose:true}).filter(x=>x.from===selected&&x.to===sq);if(m.length===1)choose(m[0]);else if(m.length>1){pending=m;$("promotion").hidden=false}}
function choose(m){if(done||busy||failed)return;played=m;g.move(m);selected="";pending=[];$("promotion").hidden=true;busy=true;render();const at=epoch;requestAnimationFrame(()=>setTimeout(()=>{if(at===epoch)grade()},0))}
const score=x=>x.kind==="mate"?"mate "+x.value:(x.value/100).toFixed(2)+" pawns";
async function grade(){const at=epoch;ctrl?.abort();ctrl=new AbortController();busy=true;failed=false;render();$("status").textContent="Assessing your move locally…";
 try{const v=await engine.grade(root,uci(played),{depth,signal:ctrl.signal});if(at!==epoch||ctrl.signal.aborted)return;
 busy=false;done=true;$("lesson").hidden=false;$("status").textContent=v.accepted?"Move accepted.":"Move needs improvement.";
 $("report").textContent=played.san+" — "+v.reason+". Preferred: "+v.best.sanPV[0]+" ("+score(v.best)+"); played: "+score(v.played)+". "+v.best.version+", depth "+depth+".";
 $("pv").textContent="Preferred variation: "+v.best.sanPV.join(" ")+" · Played variation: "+v.played.sanPV.join(" ");
 try{const k="chesslab-capablanca-engine-"+mode+"-v1",old=JSON.parse(localStorage.getItem(k)||"[]");localStorage.setItem(k,JSON.stringify([...old.slice(-199),{id:r.id,root,uci:uci(played),depth,accepted:v.accepted,hinted,version:v.best.version,best:v.best,played:v.played,time:new Date().toISOString()}]))}catch{}
 render();ChessLabTraining.completed()}catch(e){if(at!==epoch)return;busy=false;failed=true;$("status").textContent="Analysis unavailable; no grade recorded. "+e.message;render()}}
$("start").onclick=begin;$("retry").onclick=()=>played?grade():hint();$("abort").onclick=()=>ctrl?.abort();
async function hint(){if(mode==="exam"||done||busy)return;const at=epoch;ctrl?.abort();ctrl=new AbortController();busy=true;failed=false;render();try{const a=await engine.search(root,{depth,signal:ctrl.signal});if(at!==epoch||ctrl.signal.aborted)return;hinted=true;busy=false;$("status").textContent="Engine suggestion: "+a.sanPV[0];render()}catch(e){if(at!==epoch)return;busy=false;failed=true;$("status").textContent=e.message;render()}}
$("hint").onclick=hint;$("promote").onclick=()=>{const m=pending.find(x=>x.promotion===$("piece").value);if(m)choose(m)};$("cancel").onclick=()=>{pending=[];$("promotion").hidden=true};$("review-root").onclick=()=>{viewRoot=true;render()};$("review-move").onclick=()=>{viewRoot=false;render()};
attachBoardDrag($("board"),{canStart:sq=>!!g&&!done&&!busy&&!failed&&!pending.length&&!viewRoot&&g.get(sq)?.color===r.side,drop:(from,to)=>{selected=from;click(to)}});
try{
 for(const chapter of [1,2]){const response=await fetch("chapter"+chapter+".json");if(!response.ok)throw Error("Chapter data unavailable");const d=await response.json();
 for(const x of d.records){if(!x.fen||!(chapter===1?[11,12,13,14,15,16,20,21].includes(x.example):[24,33,34,35,36,37,38].includes(x.example)))continue;
 const b=new Chess(x.fen);if(chapter===1&&b.turn()==="b")b.move(x.line[0],{strict:true});if(b.isGameOver()||b.board().flat().filter(Boolean).length<=7)continue;
 data.push({...x,chapter,root:b.fen(),side:b.turn()});$("example").append(new Option("Chapter "+chapter+" · Example "+x.example+" — "+x.title,x.id))}}
 const q=new URLSearchParams(location.search),id=q.get("example");if(data.some(x=>x.id===id))$("example").value=id;else if(q.get("chapter")==="2"&&data.some(x=>x.chapter===2))$("example").value=data.find(x=>x.chapter===2).id;begin()
}catch(e){$("status").textContent=e.message}

function nextTrainingItem(skip=false){$("example").selectedIndex++;begin(skip)}
ChessLabTraining.configure({canNext:()=>done&&$("example").selectedIndex+1<$("example").options.length,advance:nextTrainingItem,canSkip:()=>!!g&&!done&&$("example").selectedIndex+1<$("example").options.length,skip:()=>nextTrainingItem(true)});
