import {repertoireItems} from "../learning/line-items.mjs";
import {readCourses,changeCourses,locate,newChapter,flatten,allVariations,saveVariation,deleteVariation,deleteSection,deleteChapter,deleteCourse,notation,coursePGN} from "./repertoire-courses.mjs";
import {STORAGE,STUDY_STORAGE,loadGraph,loadStudy,walkRepertoire,emptyGraph} from "./model.mjs";
import {OPENINGS} from "./opening-roots.mjs";
import {importRepertoirePGN} from "./interchange.mjs";
const $=id=>document.getElementById(id),cid=new URLSearchParams(location.search).get("course")||"white";let all=false;const manage=new URLSearchParams(location.search).get("manage")==="1";
const el=(tag,t,cls)=>{const e=document.createElement(tag);if(t)e.textContent=t;if(cls)e.className=cls;return e};
const button=(t,fn)=>{const e=el("button",t);e.type="button";e.onclick=fn;return e};
const link=(t,page,params)=>{const e=el("a",t,"button secondary");e.href=page+"?"+new URLSearchParams(params);return e};
const learningLink=(c,kind,params={})=>{const items=repertoireItems(c).filter(x=>(!params.chapter||x.chapterId===params.chapter)&&(!params.section||x.sectionId===params.section)&&(!params.variation||x.id===params.variation));let phase=kind;try{phase=ChessLabLearning.action("repertoire:"+c.id,items,kind)}catch{}return link(ChessLabLearning.label(phase),"../learning/line.html",{course:c.id,phase,...params})};
const flashLink=(c,params={})=>link("Flashcards","../learning/flashcards.html",{course:c.id,...params});
const status=t=>$("course-status").textContent=t;
function edit(fn){try{changeCourses(d=>fn(locate(d,cid),d));render();return true}catch(e){status(e.message);return false}}
const ask=(label,value="")=>{const x=prompt(label,value);return x?.trim()||null};
const params=(c,ch,s,v)=>({course:c.id,...(ch?{chapter:ch.id}:{}),...(s?{section:s.id}:{}),...(v?{variation:v.id}:{})});
const addLink=(c,ch=null,s=null)=>link("Create variation","studio.html",{...params(c,ch,s),root:"start",manual:"1"});
const description=(ch,s)=>[ch?.name,s?.name].filter(Boolean).join(" / ")||"Course-level";
function moveTo(v,c){
 const d=readCourses(),choices=[{name:"Unassigned variations",c:"",ch:"",s:""}];
 for(const cc of d.courses){choices.push({name:cc.name,c:cc.id,ch:"",s:""});for(const h of cc.chapters){choices.push({name:cc.name+" / "+h.name,c:cc.id,ch:h.id,s:""});for(const s of h.sections)choices.push({name:cc.name+" / "+h.name+" / "+s.name,c:cc.id,ch:h.id,s:s.id})}}
 const n=ask("Move variation to number:\n"+choices.map((x,i)=>(i+1)+". "+x.name).join("\n"));if(n===null)return;const x=choices[Number(n)-1];if(!x){status("Invalid destination.");return}
 if(x.c&&locate(d,x.c).color!==c.color&&!confirm("Change the learner colour of this variation? Existing course-specific training records are retained but do not transfer."))return;
 edit((_,d)=>saveVariation(d,x.c,x.ch,x.s,v.name,v.path,v.id,c.color))
}
function row(c,ch,s,v){const a=el("article",null,"variation-row");a.dataset.variation=v.id;a.append(el("strong",v.name),el("p",description(ch,s)+" · "+v.path.length+" plies"));if(all)a.append(el("p",notation(v.path)));
 const q=params(c,ch,s,v),actions=el("div",null,"variation-actions");
 if(!manage)actions.append(learningLink(c,"learn",q),learningLink(c,"train",q),flashLink(c,q));
 else actions.append(link("Edit line","studio.html",q),button("Rename",()=>{const n=ask("Variation name",v.name);if(n)edit(cc=>flatten(cc).find(x=>x.v.id===v.id).v.name=n)}),button("Move",()=>moveTo(v,c)),button("Delete variation",()=>{if(confirm("Delete this variation? Other variations and saved history are unchanged."))edit((_,d)=>deleteVariation(d,v.id))}));
 a.append(actions);return a
}
function addTraining(out,c,q={}){const a=el("div",null,"course-actions");a.append(learningLink(c,"learn",q),learningLink(c,"train",q),flashLink(c,q));out.append(a)}
function render(){try{
 const c=locate(readCourses(),cid);$("course-name").textContent=c.name;$("course-count").textContent=c.color+" · "+c.chapters.length+" chapters · "+flatten(c).length+" saved variations";
 try{const p=ChessLabLearning.summary("repertoire:"+c.id,repertoireItems(c));$("learning-progress").textContent=p.learned+" learned · "+p.unlearned+" not learned · "+p.trained+" trained · "+p.untrained+" not trained"}catch{$("learning-progress").textContent="Progress unavailable"}
 $("learning-actions").replaceChildren();if(!manage)$("learning-actions").append(learningLink(c,"learn"),learningLink(c,"train"),flashLink(c));
 $("manage-link").textContent=manage?"Return to learning":"Manage repertoire";$("manage-link").href="course.html?"+new URLSearchParams({course:cid,...(!manage?{manage:"1"}:{})});$("manage-link").hidden=false;
 $("management").hidden=!manage;$("legacy").hidden=!manage;$("add-course-variation").href=addLink(c).href;
 $("all-variations").textContent=all?"Chapters":"All variations";$("all-variations").setAttribute("aria-pressed",String(all));
 const root=$("chapters");root.replaceChildren();
 if(all&&manage){for(const {v,ch,s} of flatten(c))root.append(row(c,ch,s,v));if(!flatten(c).length)root.append(el("p","No saved variations yet."));return}
 if(c.variations?.length||manage){const loose=el("section",null,"course-chapter");loose.append(el("h2","Course-level variations"));if(manage)loose.append(addLink(c));for(const v of c.variations||[])loose.append(row(c,null,null,v));root.append(loose)}
 for(const ch of c.chapters){
  const a=el("article",null,"course-chapter");a.dataset.chapter=ch.id;let progress="Progress unavailable";try{const n=ChessLabLearning.summary("repertoire:"+c.id,repertoireItems(c).filter(x=>x.chapterId===ch.id));progress=n.learned+"/"+n.total+" learned · "+n.trained+"/"+n.total+" trained"}catch{}a.append(el("h2",ch.name),el("p",progress,"progress-label"));
  if(!manage)addTraining(a,c,{chapter:ch.id});
  else {const bar=el("div",null,"course-actions");bar.append(addLink(c,ch),button("Rename chapter",()=>{const n=ask("Chapter name",ch.name);if(n)edit(cc=>cc.chapters.find(x=>x.id===ch.id).name=n)}),button("Add section",()=>{const n=ask("Section name");if(n)edit(cc=>cc.chapters.find(x=>x.id===ch.id).sections.push({id:crypto.randomUUID(),name:n,variations:[]}))}),button("Delete chapter",()=>{if(confirm("Delete this chapter and its sections? All their variations will move to the course level."))edit((_,d)=>deleteChapter(d,cid,ch.id))}));a.append(bar)}
  for(const v of ch.variations||[])a.append(row(c,ch,null,v));
  for(const s of ch.sections){const section=el("section",null,"course-section");section.dataset.section=s.id;section.append(el("h3",s.name+" · "+s.variations.length+" variations"));
   if(!manage)addTraining(section,c,{chapter:ch.id,section:s.id});
   else {const bar=el("div",null,"section-actions");bar.append(addLink(c,ch,s),button("Rename section",()=>{const n=ask("Section name",s.name);if(n)edit(cc=>cc.chapters.find(x=>x.id===ch.id).sections.find(x=>x.id===s.id).name=n)}),button("Delete section",()=>{if(confirm("Delete this section? Its variations will move to the chapter level."))edit((_,d)=>deleteSection(d,cid,ch.id,s.id))}));const label=el("label","Import PGN ");const input=el("input");input.type="file";input.accept=".pgn";input.onchange=async()=>{try{const f=input.files[0];if(!f)return;if(f.size>5000000)throw Error("PGN exceeds 5 MB");const result=importRepertoirePGN(emptyGraph(),c.color,await f.text());let n=0,duplicates=0;const ok=edit((cc,d)=>{for(const path of result.variations){const target=cc.chapters.find(x=>x.id===ch.id).sections.find(x=>x.id===s.id);if(target.variations.some(v=>v.path.join(" ")===path.join(" "))){duplicates++;continue}saveVariation(d,cid,ch.id,s.id,"Imported variation "+(target.variations.length+1),path);n++}});if(ok)status(n+" variations imported; "+duplicates+" duplicates skipped.")}catch(e){status(e.message)}};label.append(input);bar.append(label);section.append(bar)}
   for(const v of s.variations)section.append(row(c,ch,s,v));a.append(section)
  }root.append(a)
 }
 }catch(e){status(e.message)}
}
$("delete-course").onclick=()=>{if(confirm("Delete this course and its organization? All variations will move to Unassigned variations.")){try{changeCourses(d=>deleteCourse(d,cid));location.href="./"}catch(e){status(e.message)}}};
$("rename-course").onclick=()=>{const c=locate(readCourses(),cid),n=ask("Course name",c.name);if(n)edit(cc=>cc.name=n)};
$("add-chapter").onclick=()=>{const n=ask("Chapter name");if(n)edit(c=>c.chapters.push(newChapter(n)))};
$("all-variations").onclick=()=>{all=!all;render()};
$("export-course").onclick=()=>{try{const p=coursePGN(locate(readCourses(),cid));if(!p)throw Error("No saved variations");const url=URL.createObjectURL(new Blob([p],{type:"application/x-chess-pgn"})),a=el("a");a.href=url;a.download="chesslab-course.pgn";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){status(e.message)}};
$("recover").onclick=()=>{try{const c=locate(readCourses(),cid),g=loadGraph(localStorage.getItem(STORAGE)),s=loadStudy(localStorage.getItem(STUDY_STORAGE)),out=$("legacy-lines");out.replaceChildren();const seen=new Set();let truncated=false;for(const root of [[],...OPENINGS.map(x=>x.path)]){const r=walkRepertoire(g,s,c.color,root,{limit:1000});truncated||=r.truncated;for(const l of r.lines){if(!l.path.length||l.path.length===root.length||(!l.prepared&&!l.terminal&&!l.cycle&&(g[c.color][l.key]||[]).length))continue;const k=l.path.join(" ");if(seen.has(k))continue;seen.add(k);const p=el("p",notation(l.path));p.append(button("Save to course",()=>{const cc=locate(readCourses(),cid),n=ask("Variation name","Recovered line "+(flatten(cc).length+1));if(n)edit((_,d)=>saveVariation(d,cid,"","",n,l.path))}));out.append(p)}}out.prepend(el("p",seen.size+" reconstructed candidates"+(truncated?" · scan limited; other paths may exist.":"")+". Save at course level, then assign as needed. Original graph contains "+Object.keys(g[c.color]).length+" positions."))}catch(e){status(e.message)}};
render();window.addEventListener("pageshow",e=>{if(e.persisted)render()});
