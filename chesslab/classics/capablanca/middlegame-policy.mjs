/* Bounded experimental practical resistance. The baseline remains Stockfish.
 * Candidates must be within 25 cp of the defender's preferred move (or preserve
 * the same mating class). Sample two successive learner decisions along the
 * engine PV; minimise the sampled fraction of acceptable learner alternatives.
 * This is NOT exhaustive minimax or a human-calibrated difficulty score. */
import {Chess} from "../../openings/vendor/chess.mjs";
import {uci,assess} from "./engine-assessment.mjs";
function push(g,u){return g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]})}
function candidates(g,best,n){return [best,...g.moves({verbose:true}).filter(m=>uci(m)!==best).sort((a,b)=>Number(!!b.captured||/[+#]/.test(b.san))-Number(!!a.captured||/[+#]/.test(a.san))||uci(a).localeCompare(uci(b))).map(uci)].slice(0,n)}
function rank(a){return a.kind==="mate"?(a.value>0?100000-Math.abs(a.value):-100000+Math.abs(a.value)):a.value}
async function screened(engine,g,best,n,opts){const fen=g.fen(),depth=Math.min(6,opts.depth),moves=g.moves({verbose:true}).map(uci),rows=[];for(const u of moves)if(u!==best){const a=await engine.search(fen,{...opts,depth,restrict:u,policyInternal:true});rows.push({u,rank:rank(a)})}rows.sort((a,b)=>b.rank-a.rank||a.u.localeCompare(b.u));return [best,...rows.slice(0,n-1).map(r=>r.u)]}
function safe(best,alternative){return best.kind===alternative.kind&&(best.kind==="cp"?alternative.value>=best.value-25:Math.sign(best.value)===Math.sign(alternative.value)&&Math.abs(alternative.value-best.value)<=2)}
export async function practicalReply(engine,fen,{depth=10,signal,opponentWidth=5,learnerWidth=4,screen=true}={}){
 if(!Number.isInteger(opponentWidth)||opponentWidth<1||opponentWidth>6||!Number.isInteger(learnerWidth)||learnerWidth<2||learnerWidth>6)throw Error("Invalid search width");
 const g=new Chess(fen),opts={depth,signal,policyInternal:true},best=await engine.search(fen,opts),results=[];
 const baselinePos=new Chess(fen);push(baselinePos,best.uci);if(baselinePos.isCheckmate())return {selected:{uci:best.uci,engine:best,stages:[],pressure:0},baseline:best,results:[{uci:best.uci,engine:best,stages:[],pressure:0}]};
 for(const u of (screen?await screened(engine,g,best.uci,opponentWidth,opts):candidates(g,best.uci,opponentWidth))){
  const a=u===best.uci?best:await engine.search(fen,{...opts,restrict:u});
  if(!safe(best,a))continue;
  const pos=new Chess(fen);push(pos,u);const stages=[];
  for(let step=0;step<2&&!pos.isGameOver();step++){
   const f=pos.fen(),b=await engine.search(f,opts),moves=candidates(pos,b.uci,learnerWidth);
   let accepted=0;const decisions=[];
   for(const m of moves){const v=m===b.uci?b:await engine.search(f,{...opts,restrict:m});const good=assess(b,v).accepted;if(good)accepted++;decisions.push({uci:m,accepted:good})}
   stages.push({fen:f,best:b.uci,accepted,sampled:moves.length,decisions});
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
