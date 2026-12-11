import {Chess} from "../../openings/vendor/chess.mjs";
import {attachBoardDrag} from "../../openings/board-input.mjs?v=1";
import {MiddlegameSession} from "./middlegame-session.mjs";
import {uci} from "./engine-assessment.mjs";
const $=id=>document.getElementById(id);
let data=[],session=null,selected="",pending=[],preview=null,review=null,epoch=0,locked=false;
function render(){
 if(!session)return;const s=session.snapshot(),board=$("board"),g=new Chess(review||preview||s.fen),can=!locked&&!s.busy&&!s.ended&&!review;
 board.dataset.fen=g.fen();
 const targets=can&&selected?g.moves({verbose:true}).filter(m=>m.from===selected).map(m=>m.to):[];
 for(let i=0;i<64;i++){const sq="abcdefgh"[i%8]+(8-Math.floor(i/8)),p=g.get(sq);let b=board.children[i];if(!b){b=document.createElement("button");b.type="button";b.dataset.square=sq;b.onclick=()=>click(sq);board.append(b)}
 const cls=((Math.floor(i/8)+i%8)%2?"dark":"light")+(can&&sq===selected?" selected":"")+(targets.includes(sq)?" target":"");if(b.className!==cls)b.className=cls;b.disabled=!can;b.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));let img=b.querySelector("img");if(p){const code=p.color+p.type.toUpperCase(),src=ChessLabAppearance.piece(code,"../../v02/pieces/"+code+".svg");if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.append(img)}if(img.getAttribute("src")!==src)img.src=src}else img?.remove()}
 $("turn").textContent=s.ended?"Session finished":locked||s.busy?"Engine analysing":"Your turn — "+(s.side==="w"?"White":"Black");
 $("progress").textContent=s.completed+" / "+s.limit+" decisions"+(s.accepted===null?"":" · "+s.accepted+" accepted")+(s.ended?" · "+(s.ended==="horizon"?"Training horizon reached":s.ended==="educational"?"Educational goal achieved":s.ended):"");
 $("abort").hidden=!locked;$("continue").hidden=!review;$("lesson").hidden=s.mode==="exam"&&!s.ended;
 for(const id of ["example","depth","mode","limit"])$(id).disabled=locked||(!s.ended&&s.mode==="exam");
 $("feedback").replaceChildren();
 if(s.ended&&s.precision){const summary=document.createElement("p");summary.textContent="Sustained precision: "+s.precision.accepted+"/"+s.precision.decisions+" accepted; mean cp loss "+(s.precision.meanLoss?.toFixed(1)??"not available")+"; worst cp loss "+(s.precision.worstLoss??"not available")+". "+(s.checkpoint?.reason||"");$("feedback").append(summary)}
 for(const [i,r] of s.records.entries()){const item=document.createElement("p");item.textContent=r.san+" — "+r.grade.reason+(r.replySAN?" · Reply: "+r.replySAN:"");if(s.ended){const b=document.createElement("button");b.textContent="Review decision "+(i+1);b.onclick=()=>{review=session.review(i).root;render()};item.append(" ",b)}$("feedback").append(item)}
}
function begin(){if(!data.length)return;if(session&&!session.snapshot().ended&&session.snapshot().mode==="exam"&&!confirm("Abandon examination?"))return;epoch++;session?.dispose();selected="";pending=[];preview=review=null;locked=false;$("promotion").hidden=true;const r=data.find(x=>x.id===$("example").value);session=new MiddlegameSession({fen:r.fen,depth:Number($("depth").value),decisions:Number($("limit").value),mode:$("mode").value,goal:r.goal?{type:r.goal,materialGain:r.materialGain}:null});$("title").textContent="Chapter "+(r.chapter||1)+" · Example "+r.example+" — "+r.title;$("lesson").textContent=r.lesson;$("status").textContent="Choose a move. This is a bounded training session.";render()}
function click(sq){if(!session||locked||pending.length||review)return;const s=session.snapshot();if(s.ended||s.busy)return;const g=new Chess(s.fen);if(g.get(sq)?.color===s.side){selected=selected===sq?"":sq;render();return}const m=g.moves({verbose:true}).filter(x=>x.from===selected&&x.to===sq);if(m.length===1)choose(m[0]);else if(m.length>1){pending=m;$("promotion").hidden=false}}
async function choose(m){if(locked)return;const at=epoch,current=session,g=new Chess(current.snapshot().fen);g.move(m);preview=g.fen();selected="";pending=[];$("promotion").hidden=true;locked=true;$("status").textContent="Assessing move and preparing opposition locally…";render();
 await new Promise(resolve=>requestAnimationFrame(()=>setTimeout(resolve,0)));if(at!==epoch)return;
 try{const s=await current.submit(uci(m));if(at!==epoch)return;$("status").textContent=s.ended?"Session complete. Review your decisions.":"Next decision.";if(s.ended){try{const k="chesslab-middlegame-"+s.mode+"-pilot-v1",old=JSON.parse(localStorage.getItem(k)||"[]");localStorage.setItem(k,JSON.stringify([...old.slice(-99),{...s,time:new Date().toISOString()}]))}catch{}}}
 catch(e){if(at!==epoch)return;$("status").textContent="Decision not recorded. "+e.message+" — choose a move again."}
 finally{if(at===epoch){locked=false;preview=null;render()}}
}
$("start").onclick=begin;$("abort").onclick=()=>{epoch++;session.cancel();locked=false;preview=null;$("status").textContent="Analysis cancelled. No decision recorded.";render()};$("continue").onclick=()=>{review=null;render()};$("promote").onclick=()=>{const m=pending.find(x=>x.promotion===$("piece").value);if(m)choose(m)};$("cancel-promotion").onclick=()=>{pending=[];$("promotion").hidden=true};
attachBoardDrag($("board"),{canStart:sq=>!!session&&!locked&&!pending.length&&!review&&!session.snapshot().ended&&new Chess(session.snapshot().fen).get(sq)?.color===session.snapshot().side,drop:(from,to)=>{selected=from;click(to)}});
try{const response=await fetch("chapter1.json");if(!response.ok)throw Error("Chapter data unavailable");data=(await response.json()).records.filter(r=>[12,13,14,15,16].includes(r.example)&&r.fen);const chapter3=await fetch("chapter3.json");if(!chapter3.ok)throw Error("Chapter III candidate unavailable");data.push(...(await chapter3.json()).records.map(r=>({...r,chapter:3})));for(const r of data)$("example").append(new Option("Example "+r.example+" — "+r.title,r.id));const id=new URLSearchParams(location.search).get("example");if(data.some(r=>r.id===id))$("example").value=id;begin()}catch(e){$("status").textContent=e.message}
