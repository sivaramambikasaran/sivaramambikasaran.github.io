const fs=require('node:fs'), path=require('node:path'), C=require('./core.js')();
const POLICY7=process.argv.includes('--policy7')||JSON.parse(fs.readFileSync(path.join(__dirname,'positions.json'),'utf8')).every(a=>a.replyPolicy===7);
function generate(C,tables,legacy){
let selected=[],used=new Set(),counts={king:0,pawn:0,defence:0,tempo:0};
function add(s,theme){let id=C.encode(s),board=[s.w,s.b,s.p].join("-");if(used.has(board)||counts[theme]>=50)return false;let ms=C.legal(s),opt=C.optimal(s,tables);if(opt.length!==1||ms.length<3||C.y(s.p)>5||((C.score(s,tables)>1)!==(s.t===0)))return false;let other={...s,t:1-s.t},tempo=C.valid(other)&&(C.score(s,tables)>1)!==(C.score(other,tables)>1);let d=C.score(s,tables)-2,tags=[theme];if(tempo&&theme!=="tempo")tags.push("tempo");if([0,7].includes(C.x(s.p)))tags.push("rook-pawn");if(C.x(s.w)===C.x(s.b)&&Math.abs(C.y(s.w)-C.y(s.b))===2||C.y(s.w)===C.y(s.b)&&Math.abs(C.x(s.w)-C.x(s.b))===2)tags.push("direct-opposition geometry");
let pv=[],cur=s,seen=new Map(),terminal="",half=0;for(let k=0;k<220;k++){if(!cur||["B","N"].includes(cur.kind)){terminal="draw";break}let key=cur.kind+":"+C.encode(cur);let n=(seen.get(key)||0)+1;seen.set(key,n);if(n===3){terminal="draw by threefold repetition";break}if(POLICY7&&half>=100){terminal="draw by fifty-move rule";break}let m=POLICY7&&cur.t!==s.t?C.challenge7(cur,tables,seen):C.best(cur,tables);if(!m){terminal=C.checked(cur)?"checkmate":"stalemate";break}pv.push({uci:m.uci,san:C.san(cur,m)});half=cur.kind==="P"&&m.f===cur.p||!m.s?0:half+1;cur=m.s}if(!terminal)throw Error("PV did not terminate "+id);
let difficulty=s.t===0?(d<=10?"foundation":d<=22?"intermediate":"advanced"):(ms.length<=4?"foundation":ms.length<=6?"intermediate":"advanced");
selected.push({id:"KPK-"+id,...s,fen:C.fen(s),theme,tags,tempo,difficulty,plies:s.t?null:d,solution:C.san(s,opt[0]),moves:ms.map(m=>({uci:m.uci,san:C.san(s,m),win:C.score(m.s,tables)>1})),pv,terminal,...(POLICY7?{replyPolicy:7}:{})});used.add(board);counts[theme]++;return true}
for(const a of legacy)if(!add({w:a.w,b:a.b,p:a.p,t:a.t,kind:"P"},a.theme))throw Error("Legacy position not accepted "+a.id);
let candidates=[];for(let i=0;i<C.SIZE;i++){let v=C.score(C.decode(i,"P"),tables);if(!v||((v>1)!==(i%2===0)))continue;let s=C.decode(i,"P");if(C.x(s.p)>3||C.y(s.p)>5)continue;let ms=C.legal(s),o=C.optimal(s,tables);if(ms.length<3||o.length!==1)continue;let rev={...s,t:1-s.t},tempo=C.valid(rev)&&(v>1)!==(C.score(rev,tables)>1);candidates.push({s,tag:s.t?"defence":o[0].f===s.p?"pawn":"king",tempo,order:((Math.imul(i,2654435761)>>>0)^0x12345678)>>>0})}
candidates.sort((a,b)=>a.order-b.order);for(const theme of ["pawn","king","defence","tempo"])for(const a of candidates){if(counts[theme]===50)break;if(theme==="tempo"?a.tempo:a.tag===theme)add(a.s,theme)}
if(selected.length!==200)throw Error("selection incomplete "+JSON.stringify(counts));selected.sort((a,b)=>a.theme.localeCompare(b.theme)||a.id.localeCompare(b.id));return {selected,counts};}
const R=C.solve('R'),Q=C.solve('Q'),P=C.solve('P',{R:R.vals,Q:Q.vals}),tables={P:P.vals,Q:Q.vals,R:R.vals};
const {selected,counts}=generate(C,tables,JSON.parse(fs.readFileSync(path.join(__dirname,'../positions.json'),'utf8')));
const extraPath=path.join(__dirname,"advanced-roots.json");
if(fs.existsSync(extraPath)){
 const extra=JSON.parse(fs.readFileSync(extraPath,"utf8")),D=require("../difficulty.js");
 for(const p of extra){
  const s={w:p.w,b:p.b,p:p.p,t:p.t,kind:p.kind};
  if(selected.some(x=>x.id===p.id)||C.fen(s)!==p.fen||C.encode(s)!==Number(p.id.slice(4))||C.optimal(s,tables).length!==1||D.fromKpk(p,C,tables).level!==p.difficulty)throw Error("Invalid advanced root "+p.id);
  selected.push(p);counts[p.theme]++;
 }
}
const encodeTable=a=>{let out=[];for(let i=0;i<a.length;i+=8192)out.push(Array.from(a.subarray(i,i+8192),v=>C.alphabet[v]).join(""));return out.join("")};
const write=(p,s)=>fs.writeFileSync(path.join(__dirname,p),s);write('positions.js','const POSITIONS='+JSON.stringify(selected)+';\n');write('positions.json',JSON.stringify(selected,null,1)+'\n');for(const [k,a] of Object.entries(tables))write('table-'+k+'.js',"const TABLE_"+k+"='"+encodeTable(a)+"';\n");write('solver-report.json',JSON.stringify({P:P.stats,Q:Q.stats,R:R.stats,counts},null,2)+'\n');console.log(P.stats,Q.stats,R.stats,counts);
