import {Chess} from "../../openings/vendor/chess.mjs";
const $=id=>document.getElementById(id);
const url="https://en.wikisource.org/wiki/Page:Chess_fundamentals_(IA_chessfundamental00capa).pdf/";
let data,record,game,line=[],cursor=0;
let section=1;
function render(){queueMicrotask(()=>ChessLabTraining.sync());
 const board=$("board"),last=cursor?game.history({verbose:true}).at(-1):null;
 for(let i=0;i<64;i++){
  const sq="abcdefgh"[i%8]+(8-Math.floor(i/8)),p=game?game.get(sq):(record.diagramOnly?.[sq]?{color:record.diagramOnly[sq][0],type:record.diagramOnly[sq][1].toLowerCase()}:null);
  let b=board.children[i];if(!b){b=document.createElement("button");b.type="button";b.disabled=true;b.dataset.square=sq;board.append(b);if(i%8===0||i>=56){const c=document.createElement("small");c.textContent=sq;b.append(c)}}
  const cls=((Math.floor(i/8)+i%8)%2?"dark":"light")+(last&&(last.from===sq||last.to===sq)?" last-move":"");if(b.className!==cls)b.className=cls;
  b.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));
  let img=b.querySelector("img");if(p){const code=p.color+p.type.toUpperCase(),src=ChessLabAppearance.piece(code,"../../v02/pieces/"+code+".svg");if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.prepend(img)}if(img.getAttribute("src")!==src)img.setAttribute("src",src)}else if(img)img.remove();
 }
 $("turn").textContent=!game?"Mobility diagram":game.isCheckmate()?"Checkmate":game.turn()==="w"?"White to move":"Black to move";
 $("moves").textContent=(game?.history({verbose:true})||[]).map(m=>m.before.split(" ").at(-1)+(m.color==="w"?". ":"... ")+m.san).join(" ");
 $("status").textContent=cursor+" / "+line.length+" half-moves"+(cursor===line.length?(game?.isCheckmate()?" · Checkmate":" · End of illustrative variation"):"");
 $("restart").disabled=$("back").disabled=cursor===0;$("next").disabled=$("end").disabled=cursor===line.length;
}
function seek(n){ChessLabTraining.reset();if(!record.fen){game=null;cursor=0;render();return}const g=new Chess(record.fen);for(const san of line.slice(0,n))g.move(san,{strict:true});game=g;cursor=n;render();if(line.length&&cursor===line.length)ChessLabTraining.completed()}
function selectVariation(){const i=Number($("variation").value),alt=i?record.alternatives[i-1]:null;line=alt?[...record.line.slice(0,alt.at),...alt.line]:record.line;$("editorial").textContent=[record.editorial,alt?.note].filter(Boolean).join(" ");seek(0)}
function selectExample(){
 record=data.records[Number($("example").value)];$("title").textContent="Example "+record.example+" — "+record.title;$("section-heading").textContent="Chapter II · Section "+record.section;$("lesson").textContent=record.lesson;
 $("source").replaceChildren(document.createTextNode("Source: 1921 edition, pp. "+record.pages.join(", ")+". "));
 const a=document.createElement("a");a.href=url+record.diagram;a.textContent="View original diagram";$("source").append(a);
 $("train-example").hidden=!record.exact&&!record.line.length;$("train-example").textContent=record.exact?"Practise with modern exact opposition":"Recall this historical line";$("train-example").href=(record.exact?"practice2.html":"recall2.html")+"?example="+encodeURIComponent(record.id);
 $("engine-example").hidden=![24,33,34,35,36,37,38].includes(record.example)||!record.fen||new Chess(record.fen).board().flat().filter(Boolean).length<=7;$("engine-example").href="assessment.html?example="+encodeURIComponent(record.id);$("variation").replaceChildren(new Option("Historical main line","0"),...record.alternatives.map((a,i)=>new Option("Alternative "+(i+1),String(i+1))));selectVariation();
}
function selectSection(){ChessLabTraining.reset();
 section=Number($("section").value);const s=data.sections.find(x=>x.number===section);
 $("concept").hidden=!s.concept;$("study-controls").hidden=!!s.concept;$("board-panel").hidden=!!s.concept;
 $("example").disabled=$("variation").disabled=!!s.concept;$("train-example").hidden=!!s.concept;
 $("example").replaceChildren(...data.records.flatMap((r,i)=>r.section===section?[new Option("Example "+r.example+" · "+r.title,String(i))]:[]));
 if(!s.concept){selectExample();return}
 $("section-heading").textContent="Chapter II · Section "+section;$("title").textContent=s.concept.title;$("lesson").textContent=s.concept.text;$("editorial").textContent="Conceptual review · original pp. 24–25; questions written by ChessLab.";
 $("source").replaceChildren();const a=document.createElement("a");a.href=url+"40";a.textContent="Read original discussion";$("source").append(a);
 const target=$("concept");target.replaceChildren();
 for(const q of s.concept.questions){const box=document.createElement("article"),p=document.createElement("p"),feedback=document.createElement("p");p.textContent=q.q;box.append(p);q.options.forEach((o,i)=>{const b=document.createElement("button");b.textContent=o;b.onclick=()=>feedback.textContent=(i===q.answer?"Correct. ":"Try again. ")+q.feedback;box.append(b)});feedback.setAttribute("role","status");box.append(feedback);target.append(box)}
}
$("section").onchange=selectSection;$("example").onchange=selectExample;$("variation").onchange=selectVariation;$("restart").onclick=()=>seek(0);$("back").onclick=()=>seek(cursor-1);$("next").onclick=()=>seek(cursor+1);$("end").onclick=()=>seek(line.length);
try{
 const response=await fetch("chapter2.json");if(!response.ok)throw Error("Source data unavailable");data=await response.json();
 for(const s of data.sections){$("section").append(new Option(s.number+". "+s.title,String(s.number)));const li=document.createElement("li"),b=document.createElement("button");b.textContent=s.title+" · p. "+s.page;b.onclick=()=>{$("section").value=String(s.number);selectSection()};li.append(b);$("contents").append(li)}selectSection()
}catch(e){$("status").textContent=e.message}

function moreTrainingItems(){return !!data&&!!record&&!$("board-panel").hidden&&($("variation").selectedIndex+1<$("variation").options.length||$("example").selectedIndex+1<$("example").options.length||$("section").selectedIndex+1<$("section").options.length)}
function nextTrainingItem(){if($("variation").selectedIndex+1<$("variation").options.length){$("variation").selectedIndex++;selectVariation()}else if($("example").selectedIndex+1<$("example").options.length){$("example").selectedIndex++;selectExample()}else if($("section").selectedIndex+1<$("section").options.length){$("section").selectedIndex++;selectSection();if($("board-panel").hidden)ChessLabTraining.setMonk(false)}}
ChessLabTraining.configure({canNext:()=>moreTrainingItems()&&cursor===line.length,advance:nextTrainingItem,canSkip:()=>moreTrainingItems()&&cursor<line.length,skip:nextTrainingItem});
