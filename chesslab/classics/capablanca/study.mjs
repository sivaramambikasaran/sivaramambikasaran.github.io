import {Chess} from "../../openings/vendor/chess.mjs";
const $=id=>document.getElementById(id);
const url="https://en.wikisource.org/wiki/Page:Chess_fundamentals_(IA_chessfundamental00capa).pdf/";
let data,record,game,line=[],cursor=0;
function render(){
 const board=$("board"),last=cursor?game.history({verbose:true}).at(-1):null;
 for(let i=0;i<64;i++){
  const sq="abcdefgh"[i%8]+(8-Math.floor(i/8)),p=game.get(sq);
  let b=board.children[i];if(!b){b=document.createElement("button");b.type="button";b.disabled=true;b.dataset.square=sq;board.append(b);if(i%8===0||i>=56){const c=document.createElement("small");c.textContent=sq;b.append(c)}}
  const cls=((Math.floor(i/8)+i%8)%2?"dark":"light")+(last&&(last.from===sq||last.to===sq)?" last-move":"");if(b.className!==cls)b.className=cls;
  b.setAttribute("aria-label",sq+(p?" "+p.color+" "+p.type:" empty"));
  let img=b.querySelector("img");if(p){const code=p.color+p.type.toUpperCase(),src=ChessLabAppearance.piece(code,"../../v02/pieces/"+code+".svg");if(!img){img=document.createElement("img");img.alt="";img.draggable=false;b.prepend(img)}if(img.getAttribute("src")!==src)img.setAttribute("src",src)}else if(img)img.remove();
 }
 $("turn").textContent=game.isCheckmate()?"Checkmate":game.turn()==="w"?"White to move":"Black to move";
 $("moves").textContent=game.history().map((s,i)=>(i%2===0?Math.floor(i/2)+1+". ":"")+s).join(" ");
 $("status").textContent=cursor+" / "+line.length+" half-moves"+(cursor===line.length?(game.isCheckmate()?" · Checkmate":" · End of illustrative variation"):"");
 $("restart").disabled=$("back").disabled=cursor===0;$("next").disabled=$("end").disabled=cursor===line.length;
}
function seek(n){const g=new Chess(record.fen);for(const san of line.slice(0,n))g.move(san,{strict:true});game=g;cursor=n;render()}
function selectVariation(){const i=Number($("variation").value),alt=i?record.alternatives[i-1]:null;line=alt?[...record.line.slice(0,alt.at),...alt.line]:record.line;$("editorial").textContent=[record.editorial,alt?.note].filter(Boolean).join(" ");seek(0)}
function selectExample(){
 record=data.records[Number($("example").value)];$("title").textContent="Example "+record.example+" — "+record.title;$("lesson").textContent=record.lesson;
 $("source").replaceChildren(document.createTextNode("Source: 1921 edition, pp. "+record.pages.join(", ")+". "));
 const a=document.createElement("a");a.href=url+record.diagram;a.textContent="View original diagram";$("source").append(a);
 $("variation").replaceChildren(new Option("Historical main line","0"),...record.alternatives.map((a,i)=>new Option("Alternative "+(i+1),String(i+1))));selectVariation();
}
$("example").onchange=selectExample;$("variation").onchange=selectVariation;$("restart").onclick=()=>seek(0);$("back").onclick=()=>seek(cursor-1);$("next").onclick=()=>seek(cursor+1);$("end").onclick=()=>seek(line.length);
try{
 const response=await fetch("chapter1.json");if(!response.ok)throw Error("Source data unavailable");data=await response.json();
 for(const [i,r] of data.records.entries())$("example").append(new Option("Example "+r.example+" · "+r.title,String(i)));
 for(const s of data.sections){const li=document.createElement("li");li.textContent=s.title+" · p. "+s.page+(s.number===1?" · study pilot":" · pending");$("contents").append(li)}selectExample()
}catch(e){$("status").textContent=e.message}
