import {makeGame,emptyGraph,emptyStudy,addEdge,play,togglePrepared} from "./model.mjs";
export const COURSE_KEY="chesslab-repertoire-courses-v1";
const uid=()=>crypto.randomUUID(),title=s=>{s=String(s??"").trim();if(!s||s.length>160)throw Error("Enter a name (1–160 characters).");return s};
export function newChapter(name="Main lines"){return {id:uid(),name:title(name),variations:[],sections:[{id:uid(),name:"General",variations:[]}]}}
export function newCourse(name,color,id=uid()){if(!["white","black"].includes(color))throw Error("Invalid colour");return {id,name:title(name),color,variations:[],chapters:[newChapter()]}}
export function defaults(){return {schema:1,inbox:[],courses:[{id:"white",name:"White repertoire",color:"white",variations:[],chapters:[{id:"white-main",name:"Main lines",variations:[],sections:[{id:"white-general",name:"General",variations:[]}]}]},{id:"black",name:"Black repertoire",color:"black",variations:[],chapters:[{id:"black-main",name:"Main lines",variations:[],sections:[{id:"black-general",name:"General",variations:[]}]}]}]}}
const own=(o)=>o.variations??[];
export function flatten(c){return [...own(c).map(v=>({v,ch:null,s:null,container:c})),...c.chapters.flatMap(ch=>[...own(ch).map(v=>({v,ch,s:null,container:ch})),...ch.sections.flatMap(s=>s.variations.map(v=>({v,ch,s,container:s})))])]}
export function allVariations(d){return [...(d.inbox??[]).map(v=>({v,c:null,ch:null,s:null,container:d,inbox:true})),...d.courses.flatMap(c=>flatten(c).map(x=>({...x,c,inbox:false})))]}
export function loadCourses(raw){if(!raw)return defaults();const d=JSON.parse(raw);if(d.schema!==1||!Array.isArray(d.courses))throw Error("Invalid repertoire courses");const ids=new Set();const id=x=>{if(typeof x!=="string"||!x||ids.has(x))throw Error("Invalid or duplicate ID");ids.add(x)};
 const vars=(a,inbox=false)=>{if(!Array.isArray(a))throw Error("Invalid variations");for(const v of a){id(v.id);title(v.name);if(!Array.isArray(v.path)||!v.path.length)throw Error("Invalid variation");if(inbox&&!["white","black"].includes(v.color))throw Error("Invalid unassigned colour");makeGame(v.path)}};
 d.inbox??=[];vars(d.inbox,true);
 for(const c of d.courses){id(c.id);title(c.name);if(!["white","black"].includes(c.color)||!Array.isArray(c.chapters))throw Error("Invalid course");c.variations??=[];vars(c.variations);for(const ch of c.chapters){id(ch.id);title(ch.name);if(!Array.isArray(ch.sections))throw Error("Invalid chapter");ch.variations??=[];vars(ch.variations);for(const s of ch.sections){id(s.id);title(s.name);vars(s.variations)}}}return d}
export const readCourses=()=>loadCourses(localStorage.getItem(COURSE_KEY));
export function changeCourses(fn){const d=readCourses(),result=fn(d);loadCourses(JSON.stringify(d));localStorage.setItem(COURSE_KEY,JSON.stringify(d));return result}
export function locate(d,id){const c=d.courses.find(c=>c.id===id);if(!c)throw Error("Course not found");return c}
export function destination(d,cid="",chid="",sid=""){if(!cid){if(chid||sid)throw Error("Select a course first");return {c:null,ch:null,s:null,rows:d.inbox??=([])}}
 const c=locate(d,cid);if(!chid){if(sid)throw Error("Select a chapter first");return {c,ch:null,s:null,rows:c.variations??=([])}}
 const ch=c.chapters.find(x=>x.id===chid);if(!ch)throw Error("Choose a valid chapter");if(!sid)return {c,ch,s:null,rows:ch.variations??=([])};
 const s=ch.sections.find(x=>x.id===sid);if(!s)throw Error("Choose a valid section");return {c,ch,s,rows:s.variations}}
const sourceRows=x=>x.inbox?x.container.inbox:x.container.variations;
export function saveVariation(d,cid,chid,sid,name,path,vid=null,color="white"){const target=destination(d,cid||"",chid||"",sid||"");if(!Array.isArray(path)||!path.length)throw Error("Play at least one move");makeGame(path);name=title(name);const old=vid?allVariations(d).find(x=>x.v.id===vid):null;if(vid&&!old)throw Error("Variation no longer exists");
 const duplicate=target.rows.find(v=>v.id!==vid&&v.path.join(" ")===path.join(" "));if(duplicate)throw Error("This line is already saved in this location");const v={id:vid||uid(),name,path:[...path]};if(!target.c){v.color=old?.c?.color||old?.v.color||color;if(!["white","black"].includes(v.color))throw Error("Invalid colour")}
 if(old){const rows=sourceRows(old);rows.splice(rows.indexOf(old.v),1)}target.rows.push(v);return v}
export function deleteVariation(d,vid){const x=allVariations(d).find(x=>x.v.id===vid);if(!x)throw Error("Variation not found");sourceRows(x).splice(sourceRows(x).indexOf(x.v),1)}
/* Deleting a container preserves descendants by promoting them one level.
 * Stable variation IDs and move paths are retained, including duplicates. */
export function deleteSection(d,cid,chid,sid){const {ch,s}=destination(d,cid,chid,sid);(ch.variations??=[]).push(...s.variations);ch.sections.splice(ch.sections.indexOf(s),1)}
export function deleteChapter(d,cid,chid){const {c,ch}=destination(d,cid,chid);(c.variations??=[]).push(...own(ch),...ch.sections.flatMap(s=>s.variations));c.chapters.splice(c.chapters.indexOf(ch),1)}
export function deleteCourse(d,cid){const c=locate(d,cid);(d.inbox??=[]).push(...flatten(c).map(({v})=>({...v,color:c.color})));d.courses.splice(d.courses.indexOf(c),1)}
export function courseGraph(c){const graph=emptyGraph(),study=emptyStudy();for(const {v} of flatten(c)){const g=makeGame();for(const u of v.path){addEdge(graph,c.color,g,u);play(g,u)}if(!study[c.color].prepared.some(p=>p.join(" ")===v.path.join(" ")))togglePrepared(study,c.color,v.path)}return {graph,study}}
export function notation(path){return makeGame(path).history().map((s,i)=>i%2?s:(i/2+1)+". "+s).join(" ")}
export function coursePGN(c){return flatten(c).map(({v,ch,s})=>{const esc=x=>x.replace(/\\/g,"\\\\").replace(/"/g,'\\"');return '[Event "'+esc(c.name)+'"]\n'+(ch?'[Chapter "'+esc(ch.name)+'"]\n':'')+(s?'[Section "'+esc(s.name)+'"]\n':'')+'[Variation "'+esc(v.name)+'"]\n[Result "*"]\n\n'+notation(v.path)+' *\n'}).join("\n")}
