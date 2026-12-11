import {Chess} from "../../openings/vendor/chess.mjs";
import {attachBoardDrag} from "../../openings/board-input.mjs?v=1";
const $=id=>document.getElementById(id),C=core(),T={P:TABLE_P,Q:TABLE_Q,R:TABLE_R};
const storage="chesslab-capablanca-practice-v1", examStorage="chesslab-capablanca-exam-v1";
const codes=s=>{const sq=s=>s.charCodeAt(0)-97+8*(Number(s[1])-1);const parts=s.fen().split(" ");let w,b,p,kind;for(const row of s.board())for(const x of row||[]){if(!x)continue;if(x.type==="k"){if(x.color==="w")w=sq(x.square);else b=sq(x.square)}else{if(p!==undefined||x.color!=="w")throw Error("Outside three-piece scope");p=sq(x.square);kind=x.type.toUpperCase()}}return p===undefined?null:{w,b,p,kind,t:parts[1]==="w"?0:1}};
let data,record,g,learner="w",mode="practice",objective=1,selected="",pending=[],done=true,epoch=0,mistakes=0,assisted=false,decisions=0,seen=new Map(),review=[];
const value=s=>C.score(codes(s),T)>1?1:0;
const moves=()=>g.moves({verbose:true});
const uci=m=>m.from+m.to+(m.promotion||"");
function stateId(){const s=codes(g);return s?s.kind+":"+C.encode(s):"bare"}
function remember(){const id=stateId();seen.set(id,(seen.get(id)||0)+1)}
function result(){if(g.isCheckmate())return g.turn()==="b"?1:-1;if(g.isStalemate()||g.isInsufficientMaterial()||g.isThreefoldRepetition()||g.isDrawByFiftyMoves())return 0;return null}
function choiceValue(m){const state=codes(g),candidate=C.legal(state).find(x=>x.uci===uci(m));if(!candidate)throw Error("Independent move-list mismatch");const theoretical=C.score(candidate.s,T)>1?1:0;g.move(m);const formal=result();g.undo();return formal===null?theoretical:formal}
function render(){
 const board=$("board");board.dataset.fen=g.fen();const can=!done&&g.turn()===learner,targets=can&&selected?moves().filter(m=>m.from===selected).map(m=>m.to):[];
 for(let i=0;i<64;i++){
  const square="abcdefgh"[i%8]+(8-Math.floor(i/8)),p=g.get(square);let b=board.children[i];
  if(!b){b=document.createElement("button");b.type="button";b.dataset.square=square;b.onclick=()=>click(square);board.append(b)}
  const cls=((Math.floor(i/8)+i%8)%2?"dark":"light")+(square===selected?" selected":"")+(targets.includes(square)?" target":"");if(b.className!==cls)b.className=cls;
  if(b.disabled!==!can)b.disabled=!can;b.setAttribute("aria-label",square+(p?" "+p.color+" "+p.type:" empty"));
  let img=b.querySelector("img");if(p){const code=p.color+p.type.toUpperCase(),src=ChessLabAppearance.piece(code,"../../v02/pieces/"+code+".svg");if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.append(img)}if(img.getAttribute("src")!==src)img.src=src}else if(img)img.remove()
 }
 $("turn").textContent=done?"Attempt finished":g.turn()===learner?"Your turn — "+(learner==="w"?"White":"Black"):"Computer to move";
 $("moves").textContent=g.history({verbose:true}).map(m=>m.before.split(" ").at(-1)+(m.color==="w"?". ":"... ")+m.san).join(" ");
 $("hint").hidden=mode==="exam";$("hint").disabled=!can;
}
function finish(v,reason){
 done=true;selected="";pending=[];$("promotion").hidden=true;
 const success=v===objective,summary={id:record.id,time:new Date().toISOString(),mode,result:v,success,unassisted:success&&!assisted&&!mistakes,assisted,mistakes,decisions,reason,moves:g.history()};
 try{const key=mode==="exam"?examStorage:storage,old=JSON.parse(localStorage.getItem(key)||"[]");localStorage.setItem(key,JSON.stringify([...old.slice(-199),summary]))}catch{}
 $("status").textContent=reason;$("report").textContent=(success?"Objective achieved.":"Objective not achieved.")+" "+decisions+" learner moves · "+mistakes+" outcome-changing choices"+(assisted?" · assisted":"");
 $("review").textContent=review.map(x=>x.san+" → "+(x.value?"White win":"Draw")).join(" · ");render();
}
function advance(){
 const v=result();if(v!==null){finish(v,v===1?"Checkmate.":"Draw or terminal position.");return}
 if(mode==="practice"&&[5,6].includes(record.example)&&objective===1&&codes(g)?.kind!=="P"&&value(g)===1){finish(1,"Winning promotion verified.");return}
 render();
 if(g.turn()===learner){$("status").textContent="Choose your move.";return}
 $("status").textContent="Computer selecting an exact reply…";const at=epoch;
 requestAnimationFrame(()=>setTimeout(()=>{if(done||epoch!==at)return;
  try{const m=C.challenge7(codes(g),T,seen);if(!m)throw Error("No exact reply");g.move({from:m.uci.slice(0,2),to:m.uci.slice(2,4),promotion:m.uci[4]});remember();advance()}catch(e){done=true;$("status").textContent="Unscored: "+e.message;render()}
 },0))
}
function choose(m){
 if(done||g.turn()!==learner)return;
 const v=choiceValue(m);if(v!==objective)mistakes++;
 if(mode==="practice"&&v!==objective){selected="";$("status").textContent="This move changes the theoretical outcome. Try again.";render();return}
 decisions++;review.push({san:m.san,value:v});g.move(m);remember();selected="";pending=[];$("promotion").hidden=true;advance()
}
function click(sq){if(done||pending.length||g.turn()!==learner)return;const p=g.get(sq);if(p?.color===learner){selected=selected===sq?"":sq;render();return}const options=moves().filter(m=>m.from===selected&&m.to===sq);if(options.length===1)choose(options[0]);else if(options.length>1){pending=options;$("promotion").hidden=false}}
function begin(){
 epoch++;record=data.records.find(r=>r.id===$("example").value);g=new Chess(record.fen);learner=record.example===5?"b":"w";objective=record.example===5?0:1;mode=$("mode").value;selected="";pending=[];done=false;decisions=mistakes=0;assisted=false;seen=new Map();remember();review=[];$("promotion").hidden=true;$("report").textContent=$("review").textContent="";
 $("objective").textContent=learner==="b"?"Hold the draw as Black":record.example===6?"Promote the pawn with a win":"Deliver checkmate";$("explain").textContent=record.lesson;advance()
}
$("start").onclick=begin;$("hint").onclick=()=>{if(done||mode==="exam"||g.turn()!==learner)return;assisted=true;$("status").textContent="Outcome-preserving moves: "+moves().filter(m=>choiceValue(m)===objective).map(m=>m.san).join(", ")};
$("promote").onclick=()=>{const m=pending.find(m=>m.promotion===$("piece").value);if(m)choose(m)};$("cancel").onclick=()=>{pending=[];$("promotion").hidden=true};
attachBoardDrag($("board"),{canStart:sq=>!done&&!pending.length&&g.turn()===learner&&g.get(sq)?.color===learner,drop:(from,to)=>{selected=from;click(to)}});
try{const res=await fetch("chapter1.json");if(!res.ok)throw Error("Source data unavailable");data=await res.json();for(const r of data.records.filter(r=>[1,2,4,5,6].includes(r.example)))$("example").append(new Option("Example "+r.example+" · "+r.title,r.id));begin()}catch(e){$("status").textContent=e.message}
