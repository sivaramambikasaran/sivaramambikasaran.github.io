/* Educational completion is NOT chess adjudication. Exact move outcomes
 * are supplied by the course's existing verified oracle. No new lookups. */
(function(root){
"use strict";
function classify({pieces,goal,values,learnerTurn,checked,played,terminal,full}){
 if(full||terminal||!learnerTurn||checked||played<2||!Array.isArray(pieces)||pieces.some(x=>x.toLowerCase()==="p"))return null;
 if(!Array.isArray(values)||!values.length||values.some(v=>![-1,0,1].includes(v))||Math.max(...values)!==goal)return null;
 const material=pieces.filter(x=>x.toLowerCase()!=="k").sort().join("");
 const total=values.length,good=values.filter(v=>v===goal).length;
 let kind=null;
 // Clean elementary conversion: the pawn technique is complete, not mate.
 if(goal===1&&(material==="Q"||material==="R")&&good>=5&&5*good>=4*total)kind="conversion";
 // Equal major pieces, with many drawing choices, not a forced tactical defence.
 if(goal===0&&(material==="Qq"||material==="Rr")&&good>=8&&5*good>=3*total)kind="balanced-draw";
 return kind?{kind,goal,good,total}:null
}
function describe(c){
 return (c.kind==="conversion"?"Pawn technique completed: a tablebase win with an elementary material advantage. ":"Pawn-race/defence technique completed: a tablebase draw in a balanced major-piece ending. ")+c.good+" of "+c.total+" legal moves preserve the objective. This is a training checkpoint, not "+(c.goal?"checkmate.":"a formal draw.")+" You may continue the full ending."
}
function fromKpk(C,T,s,p,context){
 if(!s||s.p<0||!["Q","R"].includes(s.kind)||p.t||s.t!==p.t)return null;
 return classify({...context,pieces:["K","k",s.kind],goal:1,learnerTurn:true,checked:C.checked(s),values:C.legal(s).map(m=>C.score(m.s,T)>1?1:0)})
}
function fromKpkp(R,s,goal,options,context){
 if(!s||s.t!=="w"||!options||s.b.some(p=>p==="P"||p==="p"))return null;
 const legal=R.legal(s),ids=new Set(options.map(a=>a.uci));
 if(ids.size!==legal.length||options.length!==legal.length||legal.some(m=>!ids.has(m.uci)))return null;
 return classify({...context,pieces:s.b.filter(p=>p!=="."),goal,learnerTurn:true,checked:R.checked(s),values:options.map(a=>a.v)})
}
root.Completion={classify,describe,fromKpk,fromKpkp};
})(typeof module!=="undefined"?module.exports:globalThis);
