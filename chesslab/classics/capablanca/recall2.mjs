import {Chess} from "../../openings/vendor/chess.mjs";
import {attachBoardDrag} from "../../openings/board-input.mjs?v=2";
const $=id=>document.getElementById(id),uci=m=>m.from+m.to+(m.promotion||"");
let learner="w";let data,r,g,line=[],cursor=0,mode="practice",done=true,selected="",pending=[],errors=0,hints=0,decisions=0,frames=[],review=-1,epoch=0;
function render(){queueMicrotask(()=>ChessLabTraining.sync());
 if(!g)return;const view=review<0?g:new Chess(frames[review]),board=$("board"),can=!done&&g.turn()===learner&&review<0;board.dataset.fen=view.fen();
 const targets=can&&selected?g.moves({verbose:true}).filter(m=>m.from===selected).map(m=>m.to):[];
 for(let i=0;i<64;i++){const sq="abcdefgh"[i%8]+(8-Math.floor(i/8)),p=view.get(sq);let b=board.children[i];if(!b){b=document.createElement("button");b.type="button";b.dataset.square=sq;b.onclick=()=>click(sq);board.append(b)}
  const cls=((Math.floor(i/8)+i%8)%2?"dark":"light")+(can&&sq===selected?" selected":"")+(targets.includes(sq)?" target":"");if(b.className!==cls)b.className=cls;b.disabled=!can;b.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));
  let img=b.querySelector("img");if(p){const code=p.color+p.type.toUpperCase(),src=ChessLabAppearance.piece(code,"../../v02/pieces/"+code+".svg");if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.append(img)}if(img.getAttribute("src")!==src)img.setAttribute("src",src)}else img?.remove()
 }
 $("turn").textContent=review>=0?"Review "+review+" / "+(frames.length-1):done?"Attempt finished":g.turn()===learner?"Your turn — "+(learner==="w"?"White":"Black"):"Historical reply";
 const history=g.history({verbose:true});$("moves").textContent=history.slice(0,review<0?history.length:review).map(m=>m.before.split(" ").at(-1)+(m.color==="w"?". ":"... ")+m.san).join(" ");
 $("hint").hidden=mode==="exam";$("hint").disabled=!can;$("review-controls").hidden=!done||frames.length<2;$("prev").disabled=review<=0;$("next").disabled=review<0||review>=frames.length-1;
 $("example").disabled=$("variation").disabled=$("mode").disabled=!done&&mode==="exam";
}
function finish(success,reason){
 if(done)return;done=true;selected="";pending=[];$("promotion").hidden=true;$("status").textContent=reason;
 $("report").textContent=(success?"Recall completed.":"Recall attempt ended.")+" "+decisions+" recalled decisions · "+errors+" deviations · "+hints+" hints.";
 $("lesson").hidden=false;
 try{const k="chesslab-capablanca-II-recall-"+mode+"-v1",old=JSON.parse(localStorage.getItem(k)||"[]");localStorage.setItem(k,JSON.stringify([...old.slice(-199),{id:r.id,variation:Number($("variation").value),success,errors,hints,decisions,moves:g.history(),time:new Date().toISOString()}]))}catch{}
 render();if(reason!=="Abandoned.")ChessLabTraining.completed()
}
function apply(m){g.move(m);frames.push(g.fen());selected="";pending=[];$("promotion").hidden=true;render()}
function next(){if(cursor>=line.length){finish(decisions>0,"Selected historical endpoint reached.");return}
 if(g.turn()===learner){$("status").textContent="Recall the next historical move.";render();return}
 const at=epoch;render();requestAnimationFrame(()=>setTimeout(()=>{if(at!==epoch||done)return;const expected=new Chess(g.fen()).move(line[cursor],{strict:true});cursor++;apply(expected);next()},0))
}
function choose(m){if(done||g.turn()!==learner)return;const expected=new Chess(g.fen()).move(line[cursor],{strict:true});if(uci(m)!==uci(expected)){errors++;selected="";pending=[];$("promotion").hidden=true;if(mode==="practice"){$("status").textContent="Legal, but not the selected historical move. Try again.";render();return}decisions++;apply(m);finish(false,"Historical deviation; expected "+expected.san+". This does not imply a chess error.");return}decisions++;cursor++;apply(m);next()}
function click(sq){if(done||pending.length||g.turn()!==learner||review>=0)return;if(g.get(sq)?.color===learner){selected=selected===sq?"":sq;render();return}const options=g.moves({verbose:true}).filter(m=>m.from===selected&&m.to===sq);if(options.length===1)choose(options[0]);else if(options.length>1){pending=options;$("promotion").hidden=false}}
function variants(){r=data.records.find(x=>x.id===$("example").value);$("variation").replaceChildren(new Option("Main line","0"),...r.alternatives.map((a,i)=>new Option("Alternative "+(i+1),String(i+1))))}
function begin(){ChessLabTraining.reset();
 if(!data)return;if(!done&&mode==="exam"){if(!confirm("Abandon current recall examination?"))return;finish(false,"Abandoned.")}
 epoch++;r=data.records.find(x=>x.id===$("example").value);const alt=r.alternatives[Number($("variation").value)-1];line=alt?[...r.line.slice(0,alt.at),...alt.line]:r.line;g=new Chess(r.fen);learner=[22,23].includes(r.example)||r.id.endsWith("-24-b")?"b":"w";mode=$("mode").value;cursor=errors=hints=decisions=0;done=false;selected="";pending=[];frames=[g.fen()];review=-1;
 $("promotion").hidden=true;$("objective").textContent="Example "+r.example+" — "+r.title;$("lesson").textContent=r.lesson;$("lesson").hidden=mode==="exam";$("report").textContent="";next()
}
$("example").onchange=variants;$("start").onclick=begin;$("hint").onclick=()=>{if(!done&&mode!=="exam"&&g.turn()===learner){hints++;$("status").textContent="Historical move: "+line[cursor]}};
$("promote").onclick=()=>{const m=pending.find(m=>m.promotion===$("piece").value);if(m)choose(m)};$("cancel").onclick=()=>{pending=[];$("promotion").hidden=true};
function seek(i){if(!done)return;review=Math.max(0,Math.min(frames.length-1,i));render()}
$("review-line").onclick=()=>seek(0);$("prev").onclick=()=>seek(review-1);$("next").onclick=()=>seek(review+1);
attachBoardDrag($("board"),{canStart:sq=>!!g&&!done&&!pending.length&&review<0&&g.turn()===learner&&g.get(sq)?.color===learner,drop:(from,to)=>{selected=from;click(to)}});
try{const res=await fetch("chapter2.json");if(!res.ok)throw Error("Source unavailable");data=await res.json();for(const x of data.records.filter(x=>x.fen&&x.line.length))$("example").append(new Option("Example "+x.example+" · "+x.title,x.id));const id=new URLSearchParams(location.search).get("example");if([...$("example").options].some(x=>x.value===id))$("example").value=id;variants();begin()}catch(e){$("status").textContent=e.message}

function hasNextTrainingItem(){return !!data&&($("variation").selectedIndex+1<$("variation").options.length||$("example").selectedIndex+1<$("example").options.length)}
function nextTrainingItem(){if($("variation").selectedIndex+1<$("variation").options.length)$("variation").selectedIndex++;else{$("example").selectedIndex++;variants()}begin()}
ChessLabTraining.configure({canNext:()=>done&&hasNextTrainingItem(),advance:nextTrainingItem,canSkip:()=>!done&&!!g&&hasNextTrainingItem(),skip:()=>{finish(false,"Abandoned.");nextTrainingItem()}});
