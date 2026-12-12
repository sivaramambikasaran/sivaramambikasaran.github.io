import {readCourses,changeCourses,newCourse,flatten} from "./repertoire-courses.mjs";
import {OPENINGS} from "./opening-roots.mjs";
import {STORAGE,loadGraph,identity,makeGame} from "./model.mjs";
const $=id=>document.getElementById(id),el=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt!==undefined)n.textContent=txt;return n};
const link=(text,href,cls)=>{const n=el("a",cls,text);n.href=href;return n};
const route=(page,color,root,mode)=>page+"?"+new URLSearchParams({color,root,...(mode?{mode}:{})});
let graph=null;try{graph=loadGraph(localStorage.getItem(STORAGE))}catch{}
function actions(color,id,cid){const a=el("div","opening-actions");a.append(link("Build repertoire",route("studio.html",color,id)+(cid?"&course="+encodeURIComponent(cid):"&draft=1&manual=1"),"button primary"));if(cid)a.append(link("Course contents","course.html?course="+encodeURIComponent(cid),"button secondary"));return a}
function render(){
 const my=$("my-repertoires");my.replaceChildren();
 try{const data=readCourses();$("inbox-count").textContent=data.inbox.length;for(const course of data.courses){const c=el("article","repertoire-card");c.dataset.course=course.id;c.dataset.side=course.color;const head=el("div","repertoire-card-head"),icon=el("div","repertoire-icon"),img=el("img");const piece=course.color==="white"?"wN":"bN";img.src=ChessLabAppearance.piece(piece,"../v02/pieces/"+piece+".svg");img.alt="";img.draggable=false;icon.append(img);const title=el("div","repertoire-title");title.append(el("p","meta","Play as "+course.color),el("h3","",course.name));head.append(icon,title);const stats=el("div","repertoire-stats");for(const [count,label] of [[course.chapters.length,"Chapters"],[flatten(course).length,"Saved variations"]]){const m=el("div","repertoire-stat");m.append(el("strong","",String(count)),el("span","",label));stats.append(m)}c.append(head,stats,link("Open course","course.html?"+new URLSearchParams({course:course.id}),"button primary"));my.append(c)}if(!data.courses.length)my.append(el("p","empty","Create a repertoire to start building your opening library."))}catch(e){my.append(el("p","empty",e.message))}
 const list=$("opening-list"),q=$("opening-search").value.trim().toLowerCase(),side=$("opening-side").value;list.replaceChildren();let n=0;const available=readCourses().courses.filter(c=>c.color===side),picker=$("opening-course"),previous=picker.value;picker.replaceChildren(...available.map(c=>new Option(c.name,c.id)));if(available.some(c=>c.id===previous))picker.value=previous;const chosen=available.find(c=>c.id===picker.value);
 for(const group of [...new Set(OPENINGS.map(x=>x.group))]){
  const matches=OPENINGS.filter(x=>x.group===group&&[x.name,x.eco,x.san].join(" ").toLowerCase().includes(q));if(!matches.length)continue;
  const section=el("section","opening-group");section.append(el("h3","group-heading",group));const rows=el("div","opening-grid");
  for(const x of matches){const a=el("article","opening-card");a.dataset.opening=x.id;const title=el("div","opening-title");title.append(el("h4","",x.name),el("span","eco",x.eco));const saved=(chosen?flatten(chosen):[]).filter(({v})=>x.path.every((u,i)=>u===v.path[i])).length;a.append(title,el("p","opening-moves",x.san),el("p","progress-label",saved+" named variation"+(saved===1?"":"s")),actions(side,x.id,chosen?.id));rows.append(a);n++}section.append(rows);list.append(section)
 }if(!n)list.append(el("p","empty","No matching openings."))
}
$("opening-search").addEventListener("input",render);$("opening-side").addEventListener("change",render);$("opening-course").addEventListener("change",render);window.addEventListener("pageshow",()=>{try{graph=loadGraph(localStorage.getItem(STORAGE))}catch{graph=null}render()});render();

$("create-course").onclick=()=>{const name=prompt("Repertoire course name");if(!name?.trim())return;try{const c=changeCourses(d=>{const c=newCourse(name,$("new-course-color").value);d.courses.push(c);return c});location.href="course.html?course="+encodeURIComponent(c.id)}catch(e){alert(e.message)}};
