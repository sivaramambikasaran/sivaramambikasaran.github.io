/* Educational, finite-depth criteria: never equate a horizon with a win. */
import {Chess} from "../../openings/vendor/chess.mjs";
const weights={p:1,n:3,b:3,r:5,q:9,k:0};
export function material(fen,side){return new Chess(fen).board().flat().reduce((a,p)=>a+(p?(p.color===side?1:-1)*weights[p.type]:0),0)}
export function precision(records){
 const losses=records.map(r=>r.grade.loss).filter(Number.isFinite),failures=records.filter(r=>!r.grade.accepted).length;
 return {decisions:records.length,accepted:records.length-failures,failures,meanLoss:losses.length?losses.reduce((a,b)=>a+b,0)/losses.length:null,worstLoss:losses.length?Math.max(...losses):null,unscoredMateComparisons:records.length-losses.length};
}
export function checkpoint({goal,root,fen,side,records,positionScore,terminal}){
 const threshold=typeof goal==="object"?goal.materialGain:2;goal=typeof goal==="object"?goal.type:goal;
 const q=precision(records),gain=material(fen,side)-material(root,side);
 const score=positionScore?.kind==="cp"?positionScore.value:null,winningMate=positionScore?.kind==="mate"&&positionScore.value>0;
 const initial=records[0]?.grade.best;const maintained=positionScore&&initial?initial.kind==="mate"&&initial.value>0?winningMate:winningMate||(initial.kind==="cp"&&score!==null&&score>=initial.value-50):null;
 const evidence={initial:initial?{kind:initial.kind,value:initial.value,depth:initial.depth}:null,endpoint:positionScore?{kind:positionScore.kind,value:positionScore.value,depth:positionScore.depth}:null,maintained};
 // Actual win can end play but does not erase earlier inaccurate decisions.
 if(terminal)return {achieved:terminal==="win",reason:"Formal "+terminal,gain,precision:q,evidence};
 if(!goal||q.decisions<2||q.failures>0)return {achieved:false,gain,precision:q,evidence};
 // For material goals, require both material recovery and independently evaluated safety.
 const target=goal==="material"&&Number.isFinite(threshold)&&gain>=threshold&&(winningMate||score>=100);
 // For sustained attack, require an engine-found mate from the actual next position.
 const attack=goal==="pressure"&&(winningMate||(score>=100&&maintained===true));
 return {achieved:!!(target||attack),reason:target?"Material recovered with a favourable engine evaluation":attack?(winningMate?"Engine finds a forced mate from the current position":"Favourable attacking evaluation maintained"):"Goal not yet established",gain,precision:q,evidence};
}
