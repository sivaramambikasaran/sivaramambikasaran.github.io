import test from "node:test";import assert from "node:assert/strict";
import {PILOT,MAX_REPERTOIRE_PLY,withinHorizon,makeGame,legal,identity,emptyGraph,addEdge,removeEdge,deleteBranch,resetRepertoire,loadGraph,combine,parseMasters,parseInfo,validatePV,normalizeMastersMove,opponentMove,emptyStudy,loadStudy,marked,togglePrepared,walkRepertoire} from "./model.mjs";
test("Three Knights root, legal moves, SAN and transpositions",()=>{
 const g=makeGame(PILOT);assert.equal(g.turn(),"b");assert.equal(g.fen(),"r1bqkbnr/pppp1ppp/2n5/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R b KQkq - 3 3");
 assert(legal(g).has("g8f6"));assert.equal(identity(g),identity(makeGame(["e2e4","e7e5","b1c3","b8c6","g1f3"])));
 assert.deepEqual(validatePV(PILOT,["g8f6","f1b5"]),["Nf6","Bb5"]);assert.throws(()=>validatePV(PILOT,["a8a1"]));
});
test("union ranked independently, overlap deduplicated, cross scores",()=>{
 const g=makeGame(PILOT),row=(uci,white,draws,black)=>({uci,white,draws,black});
 const db=parseMasters({white:50,draws:40,black:30,moves:[row("g8f6",20,20,20),row("f8c5",10,10,10),row("f8b4",5,5,5),row("d7d6",1,1,1)]},g);
 const e=["g8f6","d7d6","g7g6"].map(uci=>({uci,depth:18}));
 const u=combine(g,e,db,[{uci:"f8c5",depth:18},{uci:"f8b4",depth:18}]);assert.equal(u.length,5);assert.equal(u[0].mastersRank,1);assert.equal(u[1].database.games,3);assert.equal(u[3].evaluation.depth,18);assert.equal(u[2].database,null);
 assert.throws(()=>parseMasters({white:1,draws:1,black:1,moves:[row("a8a1",1,0,0)]},g));
 assert.equal(combine(g,[],null).length,0);
});
test("local graph, transposed edge reuse, color separation, invalid import",()=>{
 const g=makeGame(PILOT),r=emptyGraph();addEdge(r,"white",g,"g8f6");addEdge(r,"white",g,"g8f6");assert.equal(r.white[identity(g)].length,1);assert.equal(Object.keys(r.black).length,0);
 assert.deepEqual(loadGraph(JSON.stringify(r)),r);assert.throws(()=>addEdge(r,"white",g,"a8a1"));removeEdge(r,"white",g,"g8f6");assert.deepEqual(r,emptyGraph());
});
test("UCI exact score parsing",()=>{assert.deepEqual(parseInfo("info depth 18 multipv 2 score cp -23 nodes 100 pv g8f6 f1b5"),{depth:18,rank:2,kind:"cp",value:-23,uci:"g8f6",pv:["g8f6","f1b5"]});assert.equal(parseInfo("info depth 18 multipv 1 score cp 20 lowerbound pv g8f6"),null)});

test("opponent modes, exclusion, explore and known gap traversal",()=>{
 const g=makeGame(PILOT),graph=emptyGraph(),study=emptyStudy();
 const rows=[{uci:"g8f6",engineRank:1,mastersRank:2},{uci:"f8c5",engineRank:2},{uci:"f8b4",mastersRank:1}];
 assert.equal(opponentMove(g,graph,"white",rows,"engine").uci,"g8f6");
 assert.equal(opponentMove(g,graph,"white",rows,"masters").uci,"f8b4");
 assert.equal(opponentMove(g,graph,"white",rows,"random",[],()=>.99).uci,"f8b4");
 addEdge(graph,"white",g,"g8f6");assert.notEqual(opponentMove(g,graph,"white",rows).uci,"g8f6");
 assert.equal(opponentMove(g,graph,"white",rows,"engine",["g8f6"]).uci,"f8c5");
 study.white.known[identity(g)]=rows;
 assert.equal(walkRepertoire(graph,study,"white",PILOT).gaps.filter(x=>x.kind==="reply").length,2);
 const p=[...PILOT,"g8f6"];togglePrepared(study,"white",p);assert(marked(study,"white",p));assert(!walkRepertoire(graph,study,"white",PILOT).gaps.some(x=>x.kind==="owner"));
 assert.deepEqual(JSON.parse(JSON.stringify(loadStudy(JSON.stringify(study)))),JSON.parse(JSON.stringify(study)));
 assert.equal(walkRepertoire(graph,study,"black",PILOT).gaps[0].kind,"owner");
});

test("reported Three Knights castling position, aliases and duplicates",()=>{
 const p=[...PILOT,"f8c5","f3e5","c6e5","d2d4","c5d6","d4e5","d6e5","f1d3","g8f6","e1g1"],g=makeGame(p);
 assert.equal(g.fen(),"r1bqk2r/pppp1ppp/5n2/4b3/4P3/2NB4/PPP2PPP/R1BQ1RK1 b kq - 3 8");
 assert.equal(normalizeMastersMove(g,"e8h8"),"e8g8");
 assert.throws(()=>normalizeMastersMove(makeGame(PILOT),"e8h8"));
 const m=(uci,white=2)=>({uci,white,draws:3,black:1});
 const raw={white:20,draws:20,black:20,moves:[m("e8h8"),m("e8g8"),m("d7d6",4),m("c7c6",3)]};
 const db=parseMasters(raw,g);assert.equal(db.rows.length,3);assert.equal(db.rows.find(x=>x.uci==="e8g8").games,6);
 assert.equal(combine(g,[{uci:"e8g8"}],db).length,3);
 assert.throws(()=>parseMasters({...raw,moves:[m("e8h8"),m("e8g8",5)]},g),/Conflicting/);
});

test("no fixed repertoire horizon; long paths retained by graph, PGN and named courses",async()=>{
 const {importRepertoirePGN}=await import("./interchange.mjs");
 const {defaults,saveVariation,flatten,courseGraph,loadCourses,notation}=await import("./repertoire-courses.mjs");
 const {DrillSession}=await import("./drill-core.mjs");
 const g=makeGame(),path=[],graph=emptyGraph();
 // deterministic nonrepeating legal 50-ply line
 const seen=new Set([identity(g)]);
 while(path.length<50){const u=[...legal(g).keys()].find(u=>{const n=makeGame([...path,u]);return !n.isGameOver()&&!seen.has(identity(n))});assert(u);addEdge(graph,"white",g,u);path.push(u);g.move({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]});seen.add(identity(g))}
 assert(withinHorizon(path));assert.equal(MAX_REPERTOIRE_PLY,Infinity);
 const imported=importRepertoirePGN(emptyGraph(),"white",notation(path)+" *");assert.equal(imported.added,50);assert.deepEqual(imported.variations,[path]);
 assert(walkRepertoire(graph,emptyStudy(),"white",[]).lines.some(x=>x.path.length===50));
 const d=defaults();saveVariation(d,"white","white-main","white-general","Long line",path);
 const c=loadCourses(JSON.stringify(d)).courses[0];assert.equal(flatten(c)[0].v.path.length,50);
 const cg=courseGraph(c),s=new DrillSession(cg.graph,cg.study,"white",[],"exam",[],path);
 for(const u of path){if(s.owner)assert(s.learner(u));else s.opponent()}
 assert.equal(s.report().outcome,"variation complete");assert(s.report().success);
 assert.equal(flatten(d.courses[1]).length,0);
});

test("knowledge pack validates legal transposition-aware data, rejects corrupt rows",async()=>{
 const {validatePack}=await import("./knowledge-pack.mjs");
 const g=makeGame(PILOT),engine=["g8f6","f8c5","f8b4"].map((uci,i)=>({uci,rank:i+1,depth:24,kind:"cp",value:0,pv:[uci],version:"Stockfish 17.1"}));
 const raw={schema:1,opening:"Three Knights",root:PILOT,maxPly:30,depth:24,count:1,source:"Lichess Broadcast",license:"CC BY-SA 4.0",ratingFilter:"Both recorded Elo >= 2200",engineSha256:"a".repeat(64),months:[{url:"https://database.lichess.org/broadcast/lichess_db_broadcast_2025-01.pgn.zst",sha256:"b".repeat(64)}],entries:[{key:identity(g),path:PILOT,engine,broadcast:[{uci:"g8f6",white:1,draws:2,black:1}]}]};
 assert.equal(validatePack(raw).count,1);
 raw.entries[0].engine[0].pv=["a8a1"];assert.throws(()=>validatePack(raw));
});

test("branch deletion prunes exclusive descendants and preserves shared transpositions, other colour and markers",()=>{
 const graph=emptyGraph(),study=emptyStudy();
 // Both move orders transpose at the pilot root.
 const a=PILOT,b=["e2e4","e7e5","b1c3","b8c6","g1f3"];
 for(const p of [a,b])for(let i=0;i<p.length;i++)addEdge(graph,"white",makeGame(p.slice(0,i)),p[i]);
 const n=[...a,"g8f6"],c=[...a,"f8c5"];
 addEdge(graph,"white",makeGame(a),"g8f6");addEdge(graph,"white",makeGame(n),"f1b5");
 addEdge(graph,"white",makeGame(a),"f8c5");addEdge(graph,"white",makeGame(c),"f1b5");
 addEdge(graph,"black",makeGame(a),"g8f6");
 togglePrepared(study,"white",[...b,"g8f6","f1b5"]);togglePrepared(study,"white",[...b,"f8c5","f1b5"]);togglePrepared(study,"white",[...n,"f1b5"]);
 const other=JSON.stringify(graph.black);
 let x=deleteBranch(graph,study,"white",a.slice(0,2),a[2]);assert(x.removedEdges>=1);
 assert(graph.white[identity(makeGame(a))].some(e=>e.uci==="g8f6"));
 assert(graph.white[identity(makeGame(n))]);assert.equal(JSON.stringify(graph.black),other);
 x=deleteBranch(graph,study,"white",b,"g8f6");assert.equal(x.removedEdges,2);
 assert(!graph.white[identity(makeGame(n))]);assert(graph.white[identity(makeGame(c))]);
 assert(!marked(study,"white",[...n,"f1b5"]));assert(!marked(study,"white",[...b,"g8f6","f1b5"]));assert(marked(study,"white",[...b,"f8c5","f1b5"]));
 resetRepertoire(graph,study,"white");assert.deepEqual(graph.white,{});assert.deepEqual(study.white,emptyStudy().white);assert.equal(JSON.stringify(graph.black),other);
 resetRepertoire(graph,study,"both");assert.deepEqual(graph,emptyGraph());assert.deepEqual(study,emptyStudy());
});

test("multi-database union retains every source top three without pooled counts",async()=>{
 const {union,settings}=await import("./multi-db.mjs");
 const g=makeGame(PILOT);
 const moves=[...legal(g).keys()].slice(0,9);
 const db=arr=>parseMasters({white:30,draws:0,black:0,moves:arr.map((uci,i)=>({uci,white:10-i,draws:0,black:0}))},g);
 const one=db(moves.slice(0,3)),two=db(moves.slice(3,6)),three=db(moves.slice(6,9));
 const rows=union(g,[],new Map([["masters",one],["classic",two],["elite",three]]));
 assert.equal(rows.length,9);assert.equal(rows[3].sourceRanks.classic,1);assert(!rows[0].engineRank);
 const s=emptyStudy();s.white.known[identity(g)]=rows.map(({uci,mastersRank})=>({uci,mastersRank}));
 assert.equal(loadStudy(JSON.stringify(s)).white.known[identity(g)].length,9);
 assert.equal(settings(null).mode,"masters");assert.deepEqual(settings(null).ids,["masters"]);assert.deepEqual(settings(JSON.stringify({mode:"masters",ids:["classic","elite"],verify:false})).ids,["classic","elite"]);
});

test("PGN interchange preserves variations, colours and transactional legality",async()=>{
 const {importRepertoirePGN,exportRepertoirePGN,coverageMetrics}=await import("./interchange.mjs");
 const graph=emptyGraph(),study=emptyStudy();
 addEdge(graph,"black",makeGame(PILOT),"g8f6");
 const before=JSON.stringify(graph);
 const pgn='[Event "Study"]\n\n1. e4 e5 2.Nf3 Nc6 3.Nc3 Nf6 (3... Bc5 4.Bb5) 4.Bb5 (4.d4) *';
 const v=importRepertoirePGN(graph,"white",pgn);
 assert.equal(v.games,1);assert.equal(v.added,10);assert.equal(JSON.stringify(graph),before);
 assert.deepEqual(v.graph.black,graph.black);
 const out=exportRepertoirePGN(v.graph,"white",PILOT);
 assert.equal(out.lines,3);
 const roundtrip=importRepertoirePGN(emptyGraph(),"white",out.pgn);
 assert.deepEqual(roundtrip.graph.white,v.graph.white);
 assert.throws(()=>importRepertoirePGN(graph,"white","1.e4 e5 (1... a1) *"));
 assert.throws(()=>importRepertoirePGN(graph,"white","1.e4 (1.d4"));
 assert.throws(()=>importRepertoirePGN(graph,"white",'[SetUp "1"]\n1.e4 *'));
 assert.equal(JSON.stringify(graph),before);
 study.white.known[identity(makeGame(PILOT))]=[{uci:"g8f6",mastersRank:1},{uci:"f8c5",mastersRank:2},{uci:"d7d6",mastersRank:3}];
 const c=coverageMetrics(v.graph,study,"white",PILOT);
 assert.equal(c.observedReplies,3);assert.equal(c.savedReplies,2);assert(c.unknown>0);
});
test("opening recall practice/exam use saved moves, gaps ungraded, no repertoire mutation",async()=>{
 const {DrillSession}=await import("./drill-core.mjs");
 const graph=emptyGraph(),study=emptyStudy(),p=[...PILOT,"g8f6"];
 addEdge(graph,"white",makeGame(PILOT),"g8f6");addEdge(graph,"white",makeGame(p),"f1b5");addEdge(graph,"white",makeGame(p),"d2d4");
 togglePrepared(study,"white",[...p,"f1b5"]);togglePrepared(study,"white",[...p,"d2d4"]);
 const before=JSON.stringify({graph,study});
 const exam=new DrillSession(graph,study,"white",PILOT,"exam");
 assert.equal(exam.opponent(),"Nf6");assert.throws(()=>exam.hint());
 assert(!exam.learner("a2a3"));assert.equal(exam.report().outcome,"repertoire deviation");assert.equal(exam.report().firstDeviation.played,"a3");
 const practice=new DrillSession(graph,study,"white",PILOT,"practice");practice.opponent();assert(!practice.learner("a2a3"));assert(!practice.outcome);
 assert(practice.learner("d2d4"));assert.equal(practice.report().outcome,"marked endpoint");assert(!practice.report().success);
 const correct=new DrillSession(graph,study,"white",PILOT,"exam");correct.opponent();assert(correct.learner("f1b5"));assert(correct.report().success);
 const gap=new DrillSession(graph,study,"black",PILOT,"exam");assert.equal(gap.check(),"coverage gap");assert(!gap.report().success);
 assert.equal(JSON.stringify({graph,study}),before)
});
test("private Classic index remains a distinct source",async()=>{
 const {validateIndex,LOCAL_IDS}=await import("./multi-db.mjs");
 assert(LOCAL_IDS.includes("classic"));
 const g=makeGame(PILOT),raw={schema:1,source:"classic",attribution:"Private fixture",maxPly:30,games:1,entries:[{key:identity(g),path:PILOT,moves:[{uci:"g8f6",white:1,draws:0,black:0}]}]};
 assert.equal(validateIndex(raw).id,"classic")
});

test("deep coverage scans actual saved branches, retains source evidence and respects endpoint/horizon",async()=>{
 const {scanCoverage}=await import("./coverage-planner.mjs");
 const graph=emptyGraph(),study=emptyStudy(),g=makeGame(),p=[];
 for(const san of "e4 e5 Nf3 Nc6 Nc3 Nf6 Bb5 Bb4 O-O O-O d3 d6 Bg5 Be6 Bxc6 bxc6 Ne2 h6 Bh4 Re8 Ng3".split(" ")){
  const mv=g.move(san),u=mv.from+mv.to+(mv.promotion||"");addEdge(graph,"white",makeGame(p),u);p.push(u)
 }
 const deep=makeGame(p),key=identity(deep);assert.equal(p.length,21);assert.equal(deep.turn(),"b");
 const moves=[...legal(deep).keys()].slice(0,4);
 const data=(us)=>({total:100,top:us.map((uci,i)=>({uci,games:30-i*5}))});
 const before=JSON.stringify({graph,study});
 const report=await scanCoverage(graph,study,"white",PILOT,(path,g)=>({databases:identity(g)===key?new Map([["broadcast",data(moves.slice(0,3))],["elite",data(moves.slice(1))]]):new Map(),canQueryMasters:true,mastersQueried:false}));
 assert.equal(report.gaps.filter(x=>x.kind==="reply").length,4);
 assert.equal(report.gaps[0].ply,21);
 assert.equal(report.gaps.find(x=>x.uci===moves[1]).evidence.length,2);
 assert(report.depths.some(d=>d.move===11&&d.observedReplies===4));
 assert(report.lookups[0].missing);
 assert.equal(JSON.stringify({graph,study}),before);
 addEdge(graph,"white",deep,moves[0]);
 const next=await scanCoverage(graph,study,"white",PILOT,(path,g)=>({databases:identity(g)===key?new Map([["broadcast",data(moves.slice(0,3))],["elite",data(moves.slice(1))]]):new Map()}));
 assert.equal(next.gaps.filter(x=>x.kind==="reply").length,3);
 assert(next.gaps.some(x=>x.kind==="owner"&&x.ply===22));
 togglePrepared(study,"white",p);
 const stopped=await scanCoverage(graph,study,"white",PILOT,()=>({databases:new Map()}));
 assert.equal(stopped.stopped.prepared,1);assert(!stopped.gaps.some(x=>x.ply>=21));
 const capped=await scanCoverage(graph,study,"white",PILOT,()=>({databases:new Map()}),{limit:2});assert(capped.truncated);
 const aborter=new AbortController();aborter.abort();await assert.rejects(scanCoverage(graph,study,"white",PILOT,()=>({}),{signal:aborter.signal}),{name:"AbortError"})
});

test("cooperative coverage returns identical complete report and cancels cleanly",async()=>{
 const {walkRepertoireAsync}=await import("./model.mjs");
 const graph=emptyGraph(),study=emptyStudy(),g=makeGame(PILOT);
 for(const u of [...legal(g).keys()].slice(0,8)){addEdge(graph,"white",g,u);const next=makeGame([...PILOT,u]);for(const v of [...legal(next).keys()].slice(0,8))addEdge(graph,"white",next,v)}
 assert.deepEqual(await walkRepertoireAsync(graph,study,"white",PILOT),walkRepertoire(graph,study,"white",PILOT));
 const c=new AbortController();c.abort();assert.equal(await walkRepertoireAsync(graph,study,"white",PILOT,{signal:c.signal}),null)
});
