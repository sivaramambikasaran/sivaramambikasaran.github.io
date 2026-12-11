/* Bounded experimental practical resistance. The baseline remains Stockfish.
 * Candidates must be within 25 cp of the defender's preferred move (or preserve
 * the same mating class). Sample two successive learner decisions along the
 * engine PV; minimise the sampled fraction of acceptable learner alternatives.
 * This is NOT exhaustive minimax or a human-calibrated difficulty score. */
import {Chess} from "../../openings/vendor/chess.mjs";
import {uci,assess} from "./engine-assessment.mjs";
function push(g,u){return g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]})}
function candidates(g,best,n){return [best,...g.moves({verbose:true}).filter(m=>uci(m)!==best).sort((a,b)=>Number(!!b.captured||/[+#]/.test(b.san))-Number(!!a.captured||/[+#]/.test(a.san))||uci(a).localeCompare(uci(b))).map(uci)].slice(0,n)}
function safe(best,alternative){return best.kind===alternative.kind&&(best.kind==="cp"?alternative.value>=best.value-25:Math.sign(best.value)===Math.sign(alternative.value)&&Math.abs(alternative.value-best.value)<=2)}
export async function practicalReply(engine,fen,{depth=10,signal,opponentWidth=3,learnerWidth=3}={}){
 if(!Number.isInteger(opponentWidth)||opponentWidth<1||opponentWidth>4||!Number.isInteger(learnerWidth)||learnerWidth<2||learnerWidth>4)throw Error("Invalid search width");
 const g=new Chess(fen),opts={depth,signal},best=await engine.search(fen,opts),results=[];
 const baselinePos=new Chess(fen);push(baselinePos,best.uci);if(baselinePos.isCheckmate())return {selected:{uci:best.uci,engine:best,stages:[],pressure:0},baseline:best,results:[{uci:best.uci,engine:best,stages:[],pressure:0}]};
 for(const u of candidates(g,best.uci,opponentWidth)){
  const a=u===best.uci?best:await engine.search(fen,{...opts,restrict:u});
  if(!safe(best,a))continue;
  const pos=new Chess(fen);push(pos,u);const stages=[];
  for(let step=0;step<2&&!pos.isGameOver();step++){
   const f=pos.fen(),b=await engine.search(f,opts),moves=candidates(pos,b.uci,learnerWidth);
   let accepted=0;
   for(const m of moves){const v=m===b.uci?b:await engine.search(f,{...opts,restrict:m});if(assess(b,v).accepted)accepted++}
   stages.push({accepted,sampled:moves.length});
   push(pos,b.uci);if(pos.isGameOver()||step===1)break;
   const r=await engine.search(pos.fen(),opts);push(pos,r.uci)
  }
  // Unobserved stages are not treated as difficult. Earlier terminal moves
  // are excluded from the precision-pressure comparison by a neutral score.
  const pressure=stages.reduce((a,s)=>a+1-s.accepted/s.sampled,0)/2;
  results.push({uci:u,engine:a,stages,pressure});
 }
 results.sort((a,b)=>b.pressure-a.pressure||Number(b.uci===best.uci)-Number(a.uci===best.uci)||a.uci.localeCompare(b.uci));
 return {selected:results[0]||{uci:best.uci,engine:best,stages:[],pressure:0},baseline:best,results};
}
