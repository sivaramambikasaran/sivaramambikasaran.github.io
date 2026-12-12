"use strict";
// Course metadata is independent of trainer implementation and progress IDs.
// Add courses here; the generated course-index.json contains only published root IDs.
const COURSES=[
 {id:"capablanca",academy:"Classical Chess Academy",title:"Capablanca · Chess Fundamentals",number:"01",level:"Foundation to intermediate",status:"classic",origin:"classic",count:49,href:"classics/capablanca/course.html",fen:"7k/8/8/8/8/8/8/2B1KB2",description:"Study the 1921 classic chapter by chapter: first principles, endgame play, and planning a win in middlegame play. Historical replay, recall and modern practice / examination.",search:"Chapter I Chapter II Chapter III opposition pawn races knight bishop queen rook mating attacks indirect attack"},
 {id:"kpk",academy:"Pawn Endgame Academy",title:"King + Pawn vs King",number:"01",level:"Foundation",status:"available",origin:"original",count:218,href:"v02/",key:"chesslab-v2",fen:"8/3K4/8/8/4k3/8/1P6/8",description:"Master key squares, opposition, pawn timing and drawing defence.",themes:4},
 {id:"kpkp",academy:"Pawn Endgame Academy",title:"King + Pawn vs King + Pawn",number:"02",level:"Intermediate",status:"available",origin:"original",count:255,href:"kpkp/",key:"chesslab-kpkp-v1",fen:"8/8/2P5/8/5p2/K4k2/8/8",description:"Calculate pawn races, promotion threats, exchanges and critical tempi.",themes:6},
 {id:"kppk",academy:"Pawn Endgame Academy",title:"King + Two Pawns vs King",number:"03",level:"Intermediate",status:"planned",origin:"original",count:100,fen:"8/4k3/8/2PP4/3K4/8/8/8",description:"Connected and isolated pawns, reserve tempi, sacrifices and stalemate traps."},
 {id:"kppkp",academy:"Pawn Endgame Academy",title:"King + Two Pawns vs King + Pawn",number:"04",level:"Intermediate",status:"planned",origin:"original",count:250,fen:"8/4k3/8/2PP4/5p2/3K4/8/8",description:"Pawn majorities, breakthroughs and complex pawn exchanges."}
];
const $=id=>document.getElementById(id);
const element=(tag,cls,text)=>{let el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el};
function board(fen){
 const el=element("div","cover-board");el.setAttribute("aria-hidden","true");
 let squares=fen.split("/").flatMap(rank=>Array.from(rank).flatMap(p=>/[1-8]/.test(p)?Array(Number(p)).fill("."):[p]));
 if(squares.length!==64)throw Error("Invalid course artwork FEN");
 squares.forEach((p,i)=>{let sq=element("span",((i>>3)+(i&7))%2?"dark":"light");if(p!=="."){let img=element("img");img.src=ChessLabAppearance.piece((p===p.toUpperCase()?"w":"b")+p.toUpperCase(),"v02/pieces/"+(p===p.toUpperCase()?"w":"b")+p.toUpperCase()+".svg");img.alt="";img.draggable=false;sq.append(img)}el.append(sq)});return el
}
function readReviews(key){
 try{let raw=localStorage.getItem(key);if(raw===null)return {};
  let data=JSON.parse(raw);if(!data||typeof data.reviews!=="object"||!data.reviews||Array.isArray(data.reviews))return null;
  return data.reviews;
 }catch{return null}
}
function summarize(ids,reviews,now=Date.now()){
 if(!Array.isArray(ids)||!ids.length||!reviews)return null;
 let attempted=0,solved=0,review=0,newCount=0;
 for(let id of ids){let r=Object.hasOwn(reviews,id)?reviews[id]:null;
  if(!r||typeof r.success!=="boolean"||!Number.isFinite(r.due)){newCount++;continue}
  attempted++;if(r.success)solved++;if(r.due<=now)review++;
 }
 return {attempted,solved,review,newCount,due:review+newCount,percent:Math.round(100*solved/ids.length),accuracy:attempted?Math.round(100*solved/attempted):null}
}
let index=null;
function link(href,label,cls){let a=element("a",cls,label);a.href=href;return a}
function metric(label,value){let d=element("div","metric");d.append(element("strong","",value),element("span","",label));return d}
function card(c){
 let art=element("div","cover");art.append(board(c.fen));
 let tag=element("span","cover-label",c.status==="available"?"COURSE "+c.number:c.status==="classic"?"CLASSICAL COURSE":"PLANNED");art.append(tag);
 let a=element("article","course-card");a.dataset.course=c.id;a.dataset.status=c.status;a.dataset.origin=c.origin;a.append(art);
 let body=element("div","course-body"),meta=element("p","meta",c.level+" · "+(c.origin==="original"?"Original ChessLab":"Public-domain classic"));
 body.append(meta,element("h3","",c.title),element("p","description",c.description),element("p","course-count",c.status==="classic"?"3 available chapters · 49 historical examples":c.count+" "+(c.status==="available"?"exercises · "+c.themes+" themes":"planned exercises")));
 if(c.status==="classic"){
  body.append(element("p","progress-label","Choose a chapter to learn, train or review flashcards."));
  const actions=element("div","course-actions");actions.append(link(c.href,"Open course","button primary"));body.append(actions);
 }else if(c.status==="available"){
  let ids=index?.[c.id],activeIds=c.id==="kpk"&&ids?ChessLabKpkCuration.active(ids):ids,s=Array.isArray(ids)&&ids.length===c.count&&new Set(ids).size===ids.length?summarize(ids,readReviews(c.key)):null;
  let progress=element("div","progress-panel");
  if(s){
   let text=element("p","progress-label",s.solved+" / "+c.count+" solved unassisted (latest result)");text.id=c.id+"-progress";
   let bar=element("progress");bar.max=c.count;bar.value=s.solved;bar.setAttribute("aria-labelledby",text.id);progress.append(text,bar);
   let metrics=element("div","metrics");metrics.append(metric("Attempted",s.attempted),metric("Review due",s.review),metric("New",s.newCount));progress.append(metrics,element("p","accuracy",s.accuracy===null?"No recorded attempts yet":s.accuracy+"% latest-result accuracy"));
  }else progress.append(element("p","accuracy","Progress unavailable on this browser. Training remains accessible."));
  const primary=element("p","progress-label");let phase="train";try{const rows=(activeIds||[]).map(id=>({id,revision:id})),p=ChessLabLearning.summary(c.id,rows);phase=ChessLabLearning.action(c.id,rows,"train");primary.textContent=ids?p.trained+" trained · "+p.untrained+" not trained":"Progress loading…"}catch{primary.textContent="Progress unavailable"}body.append(primary);if(c.id==="kpk"&&ids)body.append(element("p","progress-label",activeIds.length+" main training positions · "+(ids.length-activeIds.length)+" optional basic captures"));let main=element("div","course-actions");main.append(link(c.href+"?phase="+phase,ChessLabLearning.label(phase),"button primary"));body.append(main);const legacy=element("div","catalogue-advanced");legacy.append(progress);legacy.hidden=new URLSearchParams(location.search).get("legacy")!=="1";body.append(legacy);
  let actions=element("div","course-actions");actions.append(link(c.href+"?mode=continue"+(c.id==="kpk"?"&collection=archive":""),s&&!s.attempted?"Start course":"Continue learning","button primary"),link(c.href+"?mode=due"+(c.id==="kpk"?"&collection=archive":""),"Review due / new"+(s?" ("+s.due+")":""),"button secondary"));legacy.append(actions);
 }else{body.append(element("p","planned-note","Not yet available · curriculum in development"))}
 a.append(body);return a
}
function render(){
 let q=$("course-search").value.trim().toLowerCase(),origin=$("origin-filter").value;
 let courses=COURSES.filter(c=>(origin==="all"||c.origin===origin)&&[c.title,c.description,c.academy,c.search||""].join(" ").toLowerCase().includes(q));
 let root=$("catalogue");root.replaceChildren();let groups=new Map();
 for(let c of courses){if(!groups.has(c.academy))groups.set(c.academy,[]);groups.get(c.academy).push(c)}
 for(let [academy,items] of groups){
  let section=element("section","academy");const heading=element("div","academy-heading");heading.append(element("h2","",academy),element("span","progress-label",items.filter(c=>c.status!=="planned").length+" available"));section.append(heading);
  for(let [status,title] of [["available","Available courses"],["classic","Public-domain classical courses"],["planned","Upcoming courses"]]){
   let rows=items.filter(c=>c.status===status);if(!rows.length)continue;
   section.append(element("h3","section-label",title));let grid=element("div","course-grid");rows.forEach(c=>grid.append(card(c)));section.append(grid);
  }root.append(section)
 }
 if(!courses.length)root.append(element("p","empty","No courses match your search. Try another filter."));
 const available=COURSES.filter(c=>c.status==="available");
 $("course-total").textContent=available.length+COURSES.filter(c=>c.status==="classic").length;$("exercise-total").textContent=available.reduce((n,c)=>n+c.count,0);
}
$("course-search").addEventListener("input",render);$("origin-filter").addEventListener("change",render);
window.addEventListener("pageshow",render);window.addEventListener("storage",render);
document.addEventListener("visibilitychange",()=>{if(!document.hidden)render()});
render();
fetch("course-index.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("Course index unavailable");return r.json()}).then(data=>{index=data;render()}).catch(()=>{render()});
