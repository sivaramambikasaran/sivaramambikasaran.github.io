import assert from "node:assert/strict";
import fs from "node:fs";
import {Chess} from "../openings/vendor/chess.mjs";
import {historicalItems} from "./line-items.mjs";
import {flashcards,record,summary,shuffled,STORAGE} from "./flashcard-items.mjs";
const start=new Chess().fen(),a={id:"a",title:"A",side:"w",fen:start,path:["g1f3","g8f6","g2g3","g7g6","f1g2"]},b={id:"b",title:"B",side:"w",fen:start,path:["g2g3","g7g6","g1f3","g8f6","d2d4"]};
const cards=flashcards([a,b]);assert.equal(cards.length,4);assert.equal(cards[0].moves.length,2);
const common=cards.find(c=>c.sources.length===2&&c.sources.every(s=>s.ply===4));assert.deepEqual(common.moves.map(m=>m.uci),["d2d4","f1g2"]);
assert.equal(flashcards([a]).length,3);assert.equal(flashcards([{...a,side:"b"}]).length,2);
assert.throws(()=>flashcards([{...a,path:["e2e5"]}]));
for(const n of [1,2,3]){const data=JSON.parse(fs.readFileSync(new URL("../classics/capablanca/chapter"+n+".json",import.meta.url)));const items=historicalItems(data,n),deck=flashcards(items);let count=0;
 for(const item of items){const g=new Chess(item.fen);for(const [ply,u] of item.path.entries()){if(g.turn()===item.side){count++;const c=deck.find(c=>c.id===g.fen().split(" ").slice(0,4).join(" "));assert(c?.sources.some(s=>s.id===item.id&&s.ply===ply&&s.uci===u));assert(c.moves.some(m=>m.uci===u))}g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]})}}
 assert.equal(new Set(deck.map(c=>c.id)).size,deck.length);assert(deck.some(c=>c.sources.some(s=>s.ply>0)));console.log("FLASHCARD_BOOK",n,"lines",items.length,"decisions",count,"unique",deck.length)}
const data=new Map(),store={getItem:k=>data.get(k)||null,setItem:(k,v)=>data.set(k,v)};
record("x",common,true,store);assert.deepEqual(summary("x",cards,store),{total:4,seen:1,correct:1});record("x",common,false,store);assert.equal(summary("x",cards,store).correct,0);
assert.equal(summary("y",cards,store).seen,0);assert.equal(summary("x",[{...common,revision:"new"}],store).seen,0);assert.equal(data.size,1);assert(data.has(STORAGE));assert.equal(new Set(shuffled(cards,()=>0).map(c=>c.id)).size,4);
const promo=flashcards([{id:"p",title:"Promotion",fen:"7k/P7/8/8/8/8/8/4K3 w - - 0 1",side:"w",path:["a7a8n"]}]);assert.equal(promo[0].moves[0].uci,"a7a8n");
console.log("FLASHCARD_UNIT_PASS");
