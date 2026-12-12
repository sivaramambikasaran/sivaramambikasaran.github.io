import {Chess} from "../../openings/vendor/chess.mjs";
import {attachBoardDrag} from "../../openings/board-input.mjs?v=2";
import {Oracle,terminal,uci,key,canonical} from "./exact-oracle.mjs?v=2";
const $=id=>document.getElementById(id),C=core(),T={P:TABLE_P,Q:TABLE_Q,R:TABLE_R},oracle=new Oracle(C,T);oracle.preferNativePack=true;
const storage="chesslab-capablanca-II-practice-v1",examStorage="chesslab-capablanca-II-exam-v1";
let packPromise=null;
function ensurePacks(){if(!packPromise)packPromise=(async()=>{try{const base=await fetch('chapter2-facts.json');if(!base.ok)throw Error('Base pack unavailable');const pack=await base.json();oracle.install(pack);for(const [k,u] of Object.entries(pack.references||{})){if(!oracle.local.get(k)?.some(x=>x[0]===u))throw Error("Invalid modern reference");oracle.references.set(k,u)};
for(const [k,values] of Object.entries(pack.clockRows||{})){const i=k.lastIndexOf(" "),position=k.slice(0,i),clock=Number(k.slice(i+1)),raw=oracle.local.get(position);if(!raw||!Number.isInteger(clock)||clock<0||clock>99||Object.keys(values).length!==raw.length||raw.some(x=>![-1,0,1].includes(values[x[0]])))throw Error("Invalid clock facts");oracle.clockFacts.set(k,values)};}catch(e){$('pack-note').textContent='Supplementary pack unavailable: '+e.message+'; exact lookup fallback remains.';return} $('pack-note').textContent=oracle.local.size+' native local positions; '+oracle.seeds.size+' cached exact service positions.'})();return packPromise}
let data,record,g,learner="w",mode="practice",objective=1,selected="",pending=[],done=true,busy=false,epoch=0,ctrl=null,rows=[],ledger=[],frames=[],replay=-1,assisted=false,mistakes=0,started=0,retry=false;
const label=v=>({1:"White win",0:"Draw","-1":"Black win"})[v];
function note(s){$("status").textContent=s}
function render(){queueMicrotask(()=>ChessLabTraining.sync());
 if(!g)return;const view=replay>=0?new Chess(frames[replay].fen):g;
 const board=$("board");board.dataset.fen=view.fen();const can=!done&&!busy&&!retry&&replay<0&&g.turn()===learner,targets=can&&selected?g.moves({verbose:true}).filter(m=>m.from===selected).map(m=>m.to):[];
 const last=replay>=0?frames[replay].move:g.history({verbose:true}).at(-1);
 for(let i=0;i<64;i++){
  const square="abcdefgh"[i%8]+(8-Math.floor(i/8)),p=view.get(square);let b=board.children[i];
  if(!b){b=document.createElement("button");b.type="button";b.dataset.square=square;b.onclick=()=>click(square);board.append(b)}
  const cls=((Math.floor(i/8)+i%8)%2?"dark":"light")+(square===selected&&can?" selected":"")+(targets.includes(square)?" target":"")+(last&&(last.from===square||last.to===square)?" last-move":"");if(b.className!==cls)b.className=cls;
  if(b.disabled!==!can)b.disabled=!can;const a=square+(p?" "+p.color+" "+p.type:" empty");if(b.getAttribute("aria-label")!==a)b.setAttribute("aria-label",a);
  let img=b.querySelector("img");if(p){const code=p.color+p.type.toUpperCase(),src=ChessLabAppearance.piece(code,"../../v02/pieces/"+code+".svg");if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.append(img)}if(img.getAttribute("src")!==src)img.setAttribute("src",src)}else if(img)img.remove()
 }
 $("turn").textContent=replay>=0?"Review "+replay+" / "+(frames.length-1):done?"Attempt finished":retry?"Exact lookup paused":busy?"Checking exact position":g.turn()===learner?"Your turn — "+(learner==="w"?"White":"Black"):"Computer to move";
 const hist=g.history({verbose:true});$("moves").textContent=hist.slice(0,replay<0?hist.length:replay).map(m=>m.before.split(" ").at(-1)+(m.color==="w"?". ":"... ")+m.san).join(" ");
 $("hint").hidden=mode==="exam";$("hint").disabled=!can;$("retry").hidden=!retry;$("abandon").disabled=done;
 $("example").disabled=$("mode").disabled=!done&&mode==="exam";
 $("review-controls").hidden=!done||frames.length<2;$("prev").disabled=replay<=0;$("next").disabled=replay<0||replay>=frames.length-1;
 $("first-error").disabled=!ledger.some(x=>x.error);
}
function store(summary){
 try{const k=mode==="exam"?examStorage:storage,old=JSON.parse(localStorage.getItem(k)||"[]");localStorage.setItem(k,JSON.stringify([...old.slice(-199),summary]))}catch{}
}
function finish(v,reason,{checkpoint=false,abandoned=false}={}){
 if(done)return;done=true;busy=retry=false;selected="";pending=[];$("promotion").hidden=true;ctrl?.abort();
 const score=v===null?null:(learner==="w"?v:-v),success=score!==null&&score>=objective,errors=ledger.filter(x=>x.error);
 const summary={id:record.id,time:new Date().toISOString(),mode,result:v,success,unassisted:success&&!assisted&&!mistakes&&!errors.length,assisted,mistakes,decisions:ledger.length,reason,checkpoint,abandoned,elapsed:Math.round(performance.now()-started),moves:g.history(),ledger:ledger.slice()};
 store(summary);
 note(reason);$("report").textContent=(abandoned?"Attempt abandoned.":success?"Objective achieved.":"Objective not achieved.")+" "+ledger.length+" learner moves · "+(mistakes+errors.length)+" outcome-changing choices"+(assisted?" · assisted":"")+".";
 $("explain").hidden=false;$("facts").hidden=false;$("review").replaceChildren();
 for(const x of ledger.filter(x=>x.error)){const p=document.createElement("p");p.textContent=x.san+": "+label(x.before)+" → "+label(x.after)+". Better: "+x.alternatives.join(", ");$("review").append(p)}
 if(!errors.length&&!abandoned)$("review").textContent="No deterioration in the best available result on played learner moves.";
 render();if(!abandoned)ChessLabTraining.completed()
}
function frame(m=null){frames.push({fen:g.fen(),move:m?{from:m.from,to:m.to}:null})}
function apply(a){const m=g.move(a.m);frame(m);selected="";pending=[];$("promotion").hidden=true;rows=[];render()}
async function prepare(){
 if(done)return;const end=terminal(g);if(end){finish(end.v,end.reason);return}
 const at=epoch;ctrl?.abort();ctrl=new AbortController();const signal=ctrl.signal;busy=true;retry=false;rows=[];render();
 try{
  if(!canonical(g)){await ensurePacks();if(epoch!==at||signal.aborted)return}
  const response=await oracle.options(g,signal);if(epoch!==at||signal.aborted)return;
  rows=response.rows;$("facts").textContent=response.source;
  const sign=g.turn()==="w"?1:-1;
  if(g.history().length===0&&g.turn()===learner){
   const best=Math.max(...rows.map(a=>sign*a.v));
   if(best!==objective){if(best<0)throw Error("Modern tablebase contradicts the historical winning objective; no scored attempt.");objective=best;$("objective").textContent=best===0?"Hold at least a draw — modern tablebase correction":"Convert the verified win";$("explain").textContent=record.lesson+" Modern verification differs from the historical objective."}
  }
  if(g.turn()===learner){
   if(mode==="practice"&&false&&!$("full-ending").checked){
    const material=g.board().flat().filter(Boolean).map(p=>p.color==="w"?p.type.toUpperCase():p.type);
    const cp=Completion.classify({pieces:material,goal:objective,values:rows.map(a=>sign*a.v),learnerTurn:true,checked:g.isCheck(),played:g.history().length,terminal:false,full:false});
    if(cp){finish(sign*objective,Completion.describe(cp),{checkpoint:true});return}
   }
   busy=false;note("Choose your move.");render();return
  }
  const a=await oracle.reply(g,rows,signal);if(epoch!==at||signal.aborted)return;if(!a)throw Error("No exact reply");
  apply(a);busy=false;await prepare()
 }catch(e){if(epoch!==at||signal.aborted)return;busy=false;retry=true;note("Exact lookup unavailable. Retry to continue; no move guessed. "+e.message);render()}
}
function queuePrepare(){const at=epoch;busy=true;render();requestAnimationFrame(()=>setTimeout(()=>{if(at===epoch&&!done)prepare()},0))}
function choose(m){
 if(done||busy||retry||replay>=0||g.turn()!==learner)return;
 const a=rows.find(x=>x.u===uci(m));if(!a)return;const sign=learner==="w"?1:-1,best=Math.max(...rows.map(x=>sign*x.v)),chosen=sign*a.v;
 if(mode==="practice"&&chosen<objective){mistakes++;selected="";pending=[];$("promotion").hidden=true;note("This move does not preserve the training objective. Try again.");render();return}
 ledger.push({ply:frames.length,san:m.san,before:sign*best,after:a.v,error:chosen<best,alternatives:rows.filter(x=>sign*x.v===best).map(x=>x.m.san)});
 busy=true;apply(a);queuePrepare()
}
function click(sq){if(done||busy||retry||pending.length||replay>=0||g.turn()!==learner)return;const p=g.get(sq);if(p?.color===learner){selected=selected===sq?"":sq;render();return}const options=g.moves({verbose:true}).filter(m=>m.from===selected&&m.to===sq);if(options.length===1)choose(options[0]);else if(options.length>1){pending=options;$("promotion").hidden=false}}
function begin(){ChessLabTraining.reset();
 if(!data)return;
 if(!done&&mode==="exam"){if(!confirm("Abandon this examination and start again?"))return;finish(null,"Abandoned.",{abandoned:true})}
 ctrl?.abort();epoch++;record=data.records.find(r=>r.id===$("example").value);if(!record)return;
 g=new Chess(record.fen);learner="w";objective=1;mode=$("mode").value;
 selected="";pending=[];done=false;busy=true;retry=false;mistakes=0;assisted=false;rows=[];ledger=[];frames=[];replay=-1;frame();started=performance.now();
 $("promotion").hidden=true;$("report").textContent=$("review").textContent=$("facts").textContent="";$("explain").hidden=mode==="exam";$("facts").hidden=mode==="exam";
 $("objective").textContent=learner==="b"?"Hold at least a draw as Black":"Deliver checkmate or convert the rook advantage";$("explain").textContent=record.lesson;
 note("Preparing exact move facts.");render();queuePrepare()
}
$("start").onclick=begin;$("retry").onclick=prepare;$("abandon").onclick=()=>{if(!done&&confirm("Abandon this attempt?"))finish(null,"Abandoned.",{abandoned:true})};
$("hint").onclick=()=>{if(done||busy||retry||mode==="exam"||g.turn()!==learner)return;assisted=true;const sign=learner==="w"?1:-1,best=Math.max(...rows.map(a=>sign*a.v));note("Best-result moves: "+rows.filter(a=>sign*a.v===best).map(a=>a.m.san).join(", "))};
$("promote").onclick=()=>{const m=pending.find(m=>m.promotion===$("piece").value);if(m)choose(m)};$("cancel").onclick=()=>{pending=[];$("promotion").hidden=true};
function seek(i){if(!done)return;replay=Math.max(0,Math.min(frames.length-1,i));render();const x=ledger.find(x=>x.ply===replay+1);note(x?x.san+": "+label(x.before)+" → "+label(x.after)+". Best alternatives: "+x.alternatives.join(", "):"Played variation · half-move "+replay)}
$("review-line").onclick=()=>seek(0);$("prev").onclick=()=>seek(replay-1);$("next").onclick=()=>seek(replay+1);$("first-error").onclick=()=>{const x=ledger.find(x=>x.error);if(x)seek(x.ply-1)};
attachBoardDrag($("board"),{canStart:sq=>!!g&&!done&&!busy&&!retry&&!pending.length&&replay<0&&g.turn()===learner&&g.get(sq)?.color===learner,drop:(from,to)=>{selected=from;click(to)}});
try{
 const res=await fetch("chapter2.json");if(!res.ok)throw Error("Source data unavailable");data=await res.json();
 for(const r of data.records.filter(r=>r.exact))$("example").append(new Option("Example "+r.example+" · "+r.title,r.id));
 const req=new URLSearchParams(location.search);const id=req.get("example");if([...$("example").options].some(o=>o.value===id))$("example").value=id;
 if(req.get("mode")==="exam")$("mode").value="exam";
 begin()
}catch(e){note(e.message)}

function hasNextTrainingItem(){return !!data&&($("example").selectedIndex+1<$("example").options.length)}
function nextTrainingItem(){$("example").selectedIndex++;begin()}
ChessLabTraining.configure({canNext:()=>done&&hasNextTrainingItem(),advance:nextTrainingItem,canSkip:()=>!done&&!!g&&hasNextTrainingItem(),skip:()=>{finish(null,"Abandoned.",{abandoned:true});nextTrainingItem()}});
