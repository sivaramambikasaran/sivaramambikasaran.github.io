"use strict";
// A reference-path measure of precision demand, NOT a human rating.
// Ignore routine post-pawn mating manoeuvres, forced legal moves, repeated
// board/turn states, and all Black decisions. Count only distinct learner choices.
const Difficulty=(()=>{
 const version=1,levels=["foundation","intermediate","advanced","expert","master"];
 function summarize(decisions){
  let seen=new Set(),critical=0,streak=0,longest=0,scarcity=0,pawnCritical=0,underpromotion=0,promotionChoices=0,choices=0;
  for(const row of decisions){
   if(!row.pawn||seen.has(row.key)){streak=0;continue}
   seen.add(row.key);
   const {moves}=row,good=moves.filter(m=>m.good);
   if(!moves.length||!good.length)throw Error("Invalid decision outcomes: "+row.key);
   if(moves.some(m=>m.promo))promotionChoices++;
   if(good.every(m=>m.promo&&m.promo.toLowerCase()!=="q"))underpromotion++;
   if(moves.length<2){streak=0;continue}
   choices++;
   scarcity+=Math.min(3,Math.log2(moves.length/good.length));
   if(good.length===1){
    critical++;streak++;longest=Math.max(longest,streak);
    if(good[0].pawn)pawnCritical++;
   }else streak=0;
  }
  const score=Math.round((2*critical+longest+.5*scarcity+pawnCritical+2*underpromotion)*10)/10;
  const level=critical>=7&&score>=34?"master":critical>=4&&score>=22?"expert":score>=13?"advanced":score>=7?"intermediate":"foundation";
  return {version,level,score,critical,longest,choices,scarcity:Math.round(scarcity*100)/100,pawnCritical,underpromotion,promotionChoices};
 }
 function fromKpk(p,C,T){
  let s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind},rows=[];
  for(const step of p.pv){
   if(!s)throw Error("KPK continuation after capture "+p.id);
   let ms=C.legal(s),m=ms.find(x=>x.uci===step.uci);
   if(!m)throw Error("Invalid KPK reference "+p.id);
   if(s.t===p.t)rows.push({key:s.kind+":"+C.encode(s),pawn:s.kind==="P",
    moves:ms.map(x=>({good:(C.score(x.s,T)>1)===(p.t===0),pawn:s.kind==="P"&&x.f===s.p,promo:x.promo||""}))});
   s=m.s;
  }
  return summarize(rows)
 }
 function fromKpkp(p){
  let rows=[];
  for(const [fen,best,moves] of p.states){
   const [board,turn,castling,ep]=fen.split(" ");
   if(turn!=="w")continue;
   const squares=board.split("/").flatMap(rank=>Array.from(rank).flatMap(c=>/[1-8]/.test(c)?Array(Number(c)).fill("."):[c]));
   if(squares.length!==64)throw Error("Invalid reference board "+p.id);
   rows.push({key:[board,turn,castling,ep].join(" "),pawn:/[Pp]/.test(board),
    moves:moves.map(([uci,san,v])=>({good:v===p.objective,pawn:squares[(8-Number(uci[1]))*8+"abcdefgh".indexOf(uci[0])]==="P",promo:uci.slice(4)}))});
  }
  return summarize(rows)
 }
 function matches(profile,collection,draw=false){
  switch(collection){
   case "all":return true;
   case "only-move":return profile.critical>=3;
   case "precision":return profile.critical>=5&&profile.longest>=2;
   case "promotion":return profile.promotionChoices>0;
   case "underpromotion":return profile.underpromotion>0;
   case "defence":return draw;
   case "master":return profile.level==="master";
   default:return false
  }
 }
 function description(p){return p.critical+" critical pawn-phase decision"+(p.critical===1?"":"s")+" · longest only-move sequence "+p.longest+" · precision score "+p.score+" (reference-line estimate, not a rating)"}
 return {version,levels,summarize,fromKpk,fromKpkp,matches,description}
})();
if(typeof module!=="undefined")module.exports=Difficulty;
