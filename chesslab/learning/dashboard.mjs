import {bookItems,repertoireItems} from "./line-items.mjs";
import {flashcards,summary as recallSummary} from "./flashcard-items.mjs";
import {readCourses,flatten} from "../openings/repertoire-courses.mjs";
const P=globalThis.ChessLabLearning,$=id=>document.getElementById(id);
const node=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
const url=(page,params)=>page+"?"+new URLSearchParams(params);
const link=(href,label,primary=false)=>{const a=node("a","button "+(primary?"primary":"secondary"),label);a.href=href;return a};
function safe(fn){try{return {value:fn()}}catch{return {value:null}}}
function lineGroup(id,title,kind,items,params,href){
 const s=safe(()=>P.summary(id,items)).value;
 const f=safe(()=>recallSummary(id,flashcards(items))).value;
 return {id,title,kind,items,params,href,s,f};
}
function oldReviews(key,ids,now=Date.now()){
 const raw=localStorage.getItem(key),data=raw===null?{reviews:{}}:JSON.parse(raw);
 if(!data?.reviews||typeof data.reviews!=="object"||Array.isArray(data.reviews))throw Error("Invalid reviews");
 let due=0,newCount=0;for(const id of ids){const r=Object.hasOwn(data.reviews,id)?data.reviews[id]:null;if(!r||typeof r.success!=="boolean"||!Number.isFinite(r.due))newCount++;else if(r.due<=now)due++}
 return {due,newCount};
}
function measure(label,count,total){
 const w=node("div","dashboard-measure"),t=node("span","",label+" · "+count+" / "+total),track=node("div","dashboard-track"),fill=node("div","dashboard-fill");
 track.setAttribute("role","progressbar");track.setAttribute("aria-label",label);track.setAttribute("aria-valuemin","0");track.setAttribute("aria-valuemax",String(total||1));track.setAttribute("aria-valuenow",String(count));fill.style.width=(total?100*count/total:0)+"%";track.append(fill);w.append(t,track);return w;
}
function lineCard(g){
 const c=node("article","dashboard-card");c.dataset.scope=g.id;c.append(node("p","meta",g.kind),node("h3","",g.title),node("p","",g.items.length+" trainable variations"));
 if(g.s)c.append(measure("Learned",g.s.learned,g.s.total),measure("Trained",g.s.trained,g.s.total));else c.append(node("p","","Learning progress unavailable"));
 if(g.f)c.append(measure("Flashcards latest unaided correct",g.f.correct,g.f.total));else c.append(node("p","","Flashcard progress unavailable"));
 const actions=node("div","dashboard-actions");if(g.items.length&&g.s){const l=P.action(g.id,g.items,"learn"),t=P.action(g.id,g.items,"train");actions.append(link(url("line.html",{...g.params,phase:l}),P.label(l),g.s.unlearned>0));if(g.s.learned>0)actions.append(link(url("line.html",{...g.params,phase:t}),P.label(t),g.s.learned>g.s.trained&&g.s.unlearned===0))}
 if(g.items.length)actions.append(link(url("flashcards.html",g.params),"Flashcards"));actions.append(link(g.href,"Contents"));c.append(actions);return c;
}
function task(title,desc,href,label){const a=node("article","dashboard-task");a.append(node("h3","",title),node("p","",desc));const row=node("div","dashboard-actions");row.append(link(href,label,true));a.append(row);return a}
function nextLine(g){
 if(!g.s||!g.items.length)return null;
 if(g.s.learned>g.s.trained)return task(g.title,(g.s.learned-g.s.trained)+" learned variations ready for independent training",url("line.html",{...g.params,phase:"train"}),"Train");
 if(g.s.unlearned)return task(g.title,g.s.unlearned+" variations not yet learned",url("line.html",{...g.params,phase:"learn"}),"Learn");
 if(g.f&&g.f.correct<g.f.total)return task(g.title,(g.f.total-g.f.correct)+" flashcards without latest unaided success",url("flashcards.html",g.params),"Flashcards");
 return null;
}
let epoch=0;
async function render(){
 const at=++epoch,books=[],rep=[],puzzles=[],issues=[];
 const settled=await Promise.allSettled([1,2,3].map(bookItems));
 const names=["First Principles","Further Principles of Endgame Play","Planning a Win in Middle-game Play"];
 settled.forEach((r,i)=>{if(r.status==="fulfilled")books.push(lineGroup("capablanca:"+(i+1),"Chapter "+["I","II","III"][i]+" · "+names[i],"Chess Fundamentals",r.value,{chapter:i+1},"../classics/capablanca/course.html"));else issues.push("Chapter "+(i+1)+" unavailable")});
 let inbox=null;
 try{const d=readCourses();inbox=d.inbox.length;for(const c of d.courses){const g=lineGroup("repertoire:"+c.id,c.name,"Play as "+c.color,repertoireItems(c),{course:c.id},url("../openings/course.html",{course:c.id}));g.saved=flatten(c).length;rep.push(g)}}catch{issues.push("Repertoire library unavailable")}
 try{const response=await fetch("../course-index.json",{cache:"no-cache"});if(!response.ok)throw Error("Index unavailable");const index=await response.json();
 for(const [id,title,href,key] of [["kpk","King + Pawn vs King","../v02/","chesslab-v2"],["kpkp","King + Pawn vs King + Pawn","../kpkp/","chesslab-kpkp-v1"]]){
  const full=index[id];if(!Array.isArray(full)||!full.length||new Set(full).size!==full.length||full.some(x=>typeof x!=="string")){issues.push(title+" index unavailable");continue}
  const ids=id==="kpk"?ChessLabKpkCuration.active(full):full,items=ids.map(id=>({id,revision:id})),s=safe(()=>P.summary(id,items)).value,r=safe(()=>oldReviews(key,full)).value;
  puzzles.push({id,title,href,items,s,r,full:full.length});
 }
 }catch{issues.push("Endgame course index unavailable")}
 if(at!==epoch)return;
 const groups=[...books,...rep],bookComplete=books.length===3&&books.every(g=>g.s&&g.s.total>0&&g.s.trained===g.s.total&&g.s.learned===g.s.total);
 const complete=Number(bookComplete)+rep.filter(g=>g.s&&g.s.total>0&&g.s.trained===g.s.total&&g.s.learned===g.s.total).length+puzzles.filter(g=>g.s&&g.s.total>0&&g.s.trained===g.s.total).length;
 const partial=issues.length||groups.some(g=>!g.s||!g.f)||puzzles.some(g=>!g.s||!g.r);
 const metrics=[["Courses completed",complete],["Variations learned",groups.reduce((n,g)=>n+(g.s?.learned||0),0)],["Variations trained",groups.reduce((n,g)=>n+(g.s?.trained||0),0)],["Endgames trained",puzzles.reduce((n,g)=>n+(g.s?.trained||0),0)]];
 $("dashboard-overview").replaceChildren(...metrics.map(([label,n])=>{const a=node("div","dashboard-metric");a.dataset.metric=label;a.append(node("strong","",String(n)),node("span","",label+(partial?" · known records":"")));return a}));
 $("dashboard-books").replaceChildren(...books.map(lineCard));$("dashboard-repertoires").replaceChildren(...rep.map(lineCard));
 if(!books.length)$("dashboard-books").append(node("p","empty","Book data unavailable."));
 if(!rep.length)$("dashboard-repertoires").append(node("p","empty","No accessible repertoire courses."));
 $("dashboard-inbox").textContent=inbox===null?"Unassigned variation count unavailable.":inbox+" unassigned variations are not counted as course progress.";
 const tasks=groups.map(nextLine).filter(Boolean);
 $("dashboard-endgames").replaceChildren(...puzzles.map(g=>{
  const c=node("article","dashboard-card");c.dataset.scope=g.id;c.append(node("p","meta","Puzzle course"),node("h3","",g.title),node("p","",g.items.length+" main training positions"+(g.full>g.items.length?" · "+(g.full-g.items.length)+" optional warm-ups":"")));
  const actions=node("div","dashboard-actions");
  if(g.s){c.append(measure("Trained",g.s.trained,g.s.total));const phase=g.s.untrained?"train":"retrain";actions.append(link(url(g.href,{phase}),P.label(phase),true));if(g.s.untrained)tasks.push(task(g.title,g.s.untrained+" main positions not yet trained",url(g.href,{phase:"train"}),"Train"))}else c.append(node("p","","Training progress unavailable"));
  if(g.r){c.append(node("p","",g.r.due+" scheduled reviews due · "+g.r.newCount+" new in full archive"));const review=url(g.href,{mode:"due",...(g.id==="kpk"?{collection:"archive"}:{})});if(g.r.due+g.r.newCount)actions.append(link(review,"Review due / new"));if(g.r.due)tasks.unshift(task(g.title,g.r.due+" scheduled reviews due (plus "+g.r.newCount+" new)",review,"Review due / new"))}else c.append(node("p","","Review schedule unavailable"));
  c.append(actions);return c
 }));
 if(!puzzles.length)$("dashboard-endgames").append(node("p","empty","Endgame data unavailable."));
 $("dashboard-next").replaceChildren(...tasks.slice(0,6));if(!tasks.length)$("dashboard-next").append(node("p","empty",partial?"Some progress is unavailable. Open a course to continue.":"No outstanding tasks in current courses. Choose Relearn, Retrain or Flashcards to revise."));
 $("dashboard-status").textContent=partial?"Some progress is unavailable. Totals reflect only known records. "+issues.join(" · "):"Progress loaded from current course content and this browser. No records changed.";
}
render();window.addEventListener("pageshow",render);window.addEventListener("storage",render);document.addEventListener("visibilitychange",()=>{if(!document.hidden)render()});
