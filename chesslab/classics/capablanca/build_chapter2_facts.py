"""Native exact WDL/DTZ cache for KBNK and KQKR. Every emitted move
is independently replayed and re-probed; no external position queries.
Bounded lookahead caches complete legal rows, not just preferred moves."""
import json,sys,hashlib,io
from pathlib import Path
import chess,chess.syzygy,chess.pgn
D=Path(__file__).parent;d=json.loads((D/"chapter2.json").read_text())
rows={};refs={};paths={};pgn=[];pressure_rows={};clock_rows={};memo={}
def facts(tb,b):
 k=b.epd()
 if k in rows:return rows[k]
 if b.is_game_over():return []
 a=[]
 for m in b.legal_moves:
  s=b.san(m);b.push(m)
  try:a.append([m.uci(),s,tb.probe_wdl(b),tb.probe_dtz(b)])
  finally:b.pop()
 assert a and len(a)==b.legal_moves.count()
 rows[k]=a;return a
def tier(b,a):
 best=min(x[2] for x in a);eligible=[x for x in a if x[2]==best]
 def rank(x):return (0 if best<0 and b.is_zeroing(chess.Move.from_uci(x[0])) else 1,abs(x[3]) if best<0 else -abs(x[3]) if best>0 else 0)
 t=min(rank(x) for x in eligible);return [x for x in eligible if rank(x)==t]
def pressure(tb,b,x):
 b.push_uci(x[0])
 try:
  a=facts(tb,b)
  if not a:return 0
  top=min(y[2] for y in a)
  return 1-sum(y[2]==top for y in a)/len(a)
 finally:b.pop()
# The rounded DTZ50 boundary is resolved by native minimax over the
# remaining clock. Zeroing moves restart the exact clock; nonzeroing moves
# strictly decrease the remaining horizon. No heuristic evaluation.
def clock_bound(tb,b):
 if b.is_checkmate():return (1 if not b.turn else -1,0)
 if b.is_stalemate() or b.is_insufficient_material() or b.halfmove_clock>=100:return (0,0)
 w=tb.probe_wdl(b)
 if abs(w)!=2:return (0,0)
 absolute=(1 if w>0 else -1)*(1 if b.turn else -1)
 if b.halfmove_clock==0:return (absolute,0)
 t=b.halfmove_clock+abs(tb.probe_dtz(b))
 if t<100:return (absolute,0)
 if t>100:return (0,0)
 return (None,absolute)
def clock_value(tb,b):
 v,winner=clock_bound(tb,b)
 if v is not None:return v
 k=b.epd()+" "+str(b.halfmove_clock)
 if k in memo:return memo[k]
 attacker=(winner==1)==b.turn
 target=winner if attacker else 0
 uncertain=[]
 for m in b.legal_moves:
  b.push(m)
  try:known,who=clock_bound(tb,b)
  finally:b.pop()
  if known==target:memo[k]=target;return target
  if known is None:uncertain.append(m)
 # If a side is theoretically losing it cannot force a win; any draw
 # suffices. If winning, any proven winning move suffices. Explore only
 # unresolved successors, never the entire game tree.
 for m in uncertain:
  b.push(m)
  try:value=clock_value(tb,b)
  finally:b.pop()
  if value==target:memo[k]=target;return target
 value=0 if attacker else winner
 memo[k]=value;return value
def clock_facts(tb,b,a):
 k=b.epd()+" "+str(b.halfmove_clock);out={}
 for u,s,w,dtz in a:
  b.push_uci(u)
  try:
   # Recompute at actual halfmove clock, including terminal precedence.
   v=clock_value(tb,b)
   out[u]=v
  finally:b.pop()
 clock_rows[k]=out
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
 for r in d["records"]:
  if not r.get("exact"):continue
  b=chess.Board(r["fen"]);assert tb.probe_wdl(b)==2,r["id"]
  game=chess.pgn.Game();game.setup(b);game.headers.update({"Event":"ChessLab Chapter II modern reference "+r["id"],"Result":"1-0"});node=game;path=[]
  # Historical rows remain available in a separate study line, including errors.
  for line in [r["line"]]+[r["line"][:a["at"]]+a["line"] for a in r["alternatives"]]:
   q=b.copy()
   for s in line:facts(tb,q);q.push_san(s)
   facts(tb,q)
  for _ in range(160):
   if b.is_game_over(claim_draw=True):break
   a=facts(tb,b);clock_facts(tb,b,a);assert min(x[2] for x in a)==(-2 if b.turn else 2),(r["id"],b.fen())
   choices=tier(b,a)
   if not b.turn:
    candidates=[(pressure(tb,b,x),x) for x in choices]
    score,chosen=min(candidates,key=lambda p:(-p[0],p[1][0]))
    if b.epd() in refs:chosen=next(x for x in choices if x[0]==refs[b.epd()])
    refs[b.epd()]=chosen[0];pressure_rows[b.epd()]={"candidates":len(choices),"selectedPressure":pressure(tb,b,chosen)}
   else:chosen=min(choices,key=lambda x:x[0])
   m=b.parse_uci(chosen[0]);node=node.add_variation(m);b.push(m);path.append(chosen[0])
  assert b.is_checkmate() and not b.turn,(r["id"],len(path),b.fen())
  paths[r["id"]]=path;pgn.append(str(game));print("CHAPTER2_MODERN_REFERENCE",r["id"],len(path),"clock boundary states",len(memo),flush=True)
 for k,a in rows.items():
  b=chess.Board(k+" 0 1")
  assert len(a)==b.legal_moves.count() and {x[0] for x in a}=={m.uci() for m in b.legal_moves}
  for u,s,w,dtz in a:
   m=b.parse_uci(u);assert b.san(m)==s;b.push(m);assert (w,dtz)==(tb.probe_wdl(b),tb.probe_dtz(b));b.pop()
 for r in d["records"]:
  if not r.get("exact"):continue
  b=chess.Board(r["fen"])
  for u in paths[r["id"]]:
   a=rows[b.epd()];assert any(x[0]==u for x in tier(b,a));assert clock_rows[b.epd()+" "+str(b.halfmove_clock)][u]==1;b.push_uci(u)
  assert b.is_checkmate()
out={"version":1,"source":"native Syzygy WDL/DTZ, all legal moves independently replayed and re-probed","rows":rows,"references":refs,"paths":paths,"pressure":pressure_rows,"clockRows":clock_rows}
(D/"chapter2-facts.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
(D/"chapter2-modern.pgn").write_text("\n\n".join(pgn)+"\n")
print("CHAPTER2_FACTS_PASS",len(rows),sum(map(len,rows.values())),len(refs),sum(map(len,paths.values())),flush=True)
