import {Chess} from "../openings/vendor/chess.mjs";
import {readCourses,locate,flatten} from "../openings/repertoire-courses.mjs";
const uci=m=>m.from+m.to+(m.promotion||"");
export function historicalItems(data,chapter){
 const items=[];
 for(const r of data.records){if(!r.fen||!r.line?.length)continue;
  const side=chapter===2&&([22,23].includes(r.example)||r.id.endsWith("-24-b"))?"b":chapter===1&&r.example===5?"w":new Chess(r.fen).turn();
  for(const [i,san] of [r.line,...r.alternatives.map(a=>[...r.line.slice(0,a.at),...a.line])].entries()){
   const g=new Chess(r.fen);let decisions=0;const path=san.map(s=>{if(g.turn()===side)decisions++;return uci(g.move(s,{strict:true}))});if(!decisions)continue;
   items.push({id:r.id+":"+i,revision:JSON.stringify([r.fen,side,path]),fen:r.fen,path,side,title:"Example "+r.example+(i?" · Alternative "+i:""),section:r.section,chapter,lesson:r.lesson||""})
  }
 }return items
}
export async function bookItems(chapter){const r=await fetch(new URL("../classics/capablanca/chapter"+chapter+".json",import.meta.url));if(!r.ok)throw Error("Book unavailable");return historicalItems(await r.json(),chapter)}
export function repertoireItems(course){return flatten(course).map(({v,ch,s})=>({id:v.id,revision:JSON.stringify([course.color,v.path]),fen:new Chess().fen(),side:course.color==="white"?"w":"b",path:[...v.path],title:v.name,chapter:ch?.name||null,section:s?.name||null,chapterId:ch?.id||null,sectionId:s?.id||null})).filter(x=>x.path.some((_,i)=>i%2===(x.side==="w"?0:1)))}
export function selectedCourse(id){return locate(readCourses(),id)}
