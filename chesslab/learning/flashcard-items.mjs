/* Generate one card per distinct learner decision, not per variation.
 * Position identity retains side, castling and legal en-passant rights.
 * All stored moves at a shared position within the selected scope are valid.
 * Replay every ply legally; malformed input is an error, never guessed. */
import {Chess} from "../openings/vendor/chess.mjs";
export function flashcards(items){
 const map=new Map();
 for(const item of items){
  const g=new Chess(item.fen);
  for(let ply=0;ply<item.path.length;ply++){
   const u=item.path[ply],fen=g.fen(),m=g.moves({verbose:true}).find(m=>m.from+m.to+(m.promotion||"")===u);
   if(!m)throw Error("Invalid variation "+item.id+" at ply "+(ply+1));
   if(g.turn()===item.side){
    const id=fen.split(" ").slice(0,4).join(" ");
    let card=map.get(id);
    if(!card){card={id,fen,side:item.side,moves:[],sources:[]};map.set(id,card)}
    if(!card.moves.some(x=>x.uci===u))card.moves.push({uci:u,san:m.san});
    card.sources.push({id:item.id,title:item.title,ply,uci:u});
   }
   g.move({from:m.from,to:m.to,promotion:m.promotion});
  }
 }
 return [...map.values()].map(c=>({...c,moves:c.moves.sort((a,b)=>a.uci.localeCompare(b.uci)),revision:JSON.stringify(c.moves.map(m=>m.uci).sort())}));
}
export const STORAGE="chesslab-flashcards-v1";
function read(storage){const raw=storage.getItem(STORAGE);if(!raw)return {};const data=JSON.parse(raw);if(!data||typeof data!=="object"||Array.isArray(data))throw Error("Invalid flashcard progress");return data}
const key=(scope,card)=>JSON.stringify([scope,card.id,card.revision]);
export function record(scope,card,clean,storage=globalThis.localStorage){const d=read(storage),k=key(scope,card),old=d[k]||{attempts:0,correct:0};d[k]={attempts:old.attempts+1,correct:old.correct+Number(!!clean),latest:!!clean};storage.setItem(STORAGE,JSON.stringify(d))}
export function summary(scope,cards,storage=globalThis.localStorage){const d=read(storage);let seen=0,correct=0;for(const c of cards){const x=d[key(scope,c)];if(x){seen++;correct+=Number(x.latest===true)}}return {total:cards.length,seen,correct}}
export function shuffled(cards,random=Math.random){const q=cards.slice();for(let i=q.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[q[i],q[j]]=[q[j],q[i]]}return q}
