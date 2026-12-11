/* Compare against the prescribed move, not the globally preferred move.
 * Both restricted searches use the same root, engine and requested depth.
 * A mate/nonmate ambiguity is not proof that a move loses a forced mate. */
import {PositionEngine} from "../classics/capablanca/engine-assessment.mjs";
export function compareBook(book,played,{tolerance=50}={}){
 if(!Number.isInteger(tolerance)||tolerance<0||!["cp","mate"].includes(book?.kind)||!["cp","mate"].includes(played?.kind)||!Number.isInteger(book.value)||!Number.isInteger(played.value)||book.depth!==played.depth||book.version!==played.version)throw Error("Incomparable evaluations");
 if(book.kind==="cp"&&played.kind==="cp")return book.value-played.value<=tolerance?"good":"bad";
 if(book.kind==="mate"&&played.kind==="mate")return Math.sign(played.value)>=Math.sign(book.value)?"good":"bad";
 if(played.kind==="mate")return played.value>0?"good":"bad";
 if(book.value<0)return "good";
 return "unknown";
}
export class BookEvaluator{
 constructor(engine=new PositionEngine()){this.engine=engine}
 async compare(fen,expected,played,{signal,depth=14}={}){
  if(expected===played)return "book";
  const a=await this.engine.search(fen,{restrict:expected,depth,signal});
  const b=await this.engine.search(fen,{restrict:played,depth,signal});
  return compareBook(a,b)
 }
 dispose(){this.engine.dispose()}
}
