"""Independent legal replay, exact-key preservation, complete root/second coverage,
and practical safeguards for the supplemental cache (published cache untouched)."""
import json,sys
from pathlib import Path
import chess
D=Path(__file__).parent;T=Path(sys.argv[1])
def read(name):return json.loads((T/("chapter3-expanded-"+name+".json")).read_text())
base=json.loads((D/"chapter3-training-pack.json").read_text());pack=read("pack");audit=read("audit");cov=read("coverage")
def facts(rows):
 out={}
 for fen,depth,restrict,a in rows:
  k=(fen,depth,restrict);assert k not in out and a["depth"]==depth and "Stockfish 19" in a["version"]
  assert a["kind"] in ("cp","mate") and isinstance(a["value"],int) and a["pv"][0]==a["uci"] and (not restrict or restrict==a["uci"])
  b=chess.Board(fen);assert b.is_valid()
  for u in a["pv"]:b.push_uci(u)
  out[k]=a
 return out
old=facts(base["facts"]);extra=facts(pack["facts"]);deep=facts(audit["facts"])
assert not old.keys()&extra.keys() and not old.keys()&deep.keys()
assert all(deep[k]==v for k,v in extra.items())
F=old|extra;A=old|deep
def accepted(b,v):
 if b["uci"]==v["uci"]:return True
 if b["kind"]=="mate" and b["value"]>0:return v["kind"]=="mate" and v["value"]>0
 if v["kind"]=="mate" and v["value"]<0:return b["kind"]=="mate" and b["value"]<0
 if v["kind"]=="mate" and v["value"]>0:return True
 if b["kind"]=="mate":return True
 return max(0,b["value"]-v["value"])<=50
def policies(rows):return {(f,d):v for f,d,v in rows}
P=policies(base["policies"]);N=policies(pack["policies"]);assert len(N)==len(pack["policies"]) and not P.keys()&N.keys() and pack["policies"]==audit["policies"]
for (fen,d),a in N.items():
 assert d==10 and a["selected"] in a["results"]
 b=a["baseline"];assert b==A[(fen,d,"")]
 baseline=next(r for r in a["results"] if r["uci"]==b["uci"])
 assert a["selected"]["pressure"]>=baseline["pressure"]-1e-9
 for r in a["results"]:
  e=r["engine"];assert e==A[(fen,d,"" if r["uci"]==b["uci"] else r["uci"])]
  assert e["kind"]==b["kind"]
  if e["kind"]=="cp":assert e["value"]>=b["value"]-25
  else:assert (e["value"]>0)==(b["value"]>0) and abs(e["value"]-b["value"])<=2
  for s in r["stages"]:
   best=A[(s["fen"],d,"")];assert best["uci"]==s["best"]
   assert len(s["decisions"])==s["sampled"]
   for x in s["decisions"]:
    v=best if x["uci"]==best["uci"] else A[(s["fen"],d,x["uci"])]
    assert accepted(best,v)==x["accepted"]
   assert sum(x["accepted"] for x in s["decisions"])==s["accepted"]
  assert abs(r["pressure"]-sum(1-s["accepted"]/s["sampled"] for s in r["stages"])/2)<1e-9
P|=N
records={r["id"]:r for r in json.loads((D/"chapter3.json").read_text())["records"]}
assert cov["depth"]==14 and {r["id"] for r in cov["roots"]}==set(records)
def verify(root):
 f=root["fen"];b=chess.Board(f);best=F[(f,14,"")];assert root["best"]==best["uci"]
 rows=root["rows"];assert len(rows)==len(list(b.legal_moves)) and {r["uci"] for r in rows}=={m.uci() for m in b.legal_moves}
 for r in rows:
  u=r["uci"];a=best if u==best["uci"] else F[(f,14,u)];assert r["accepted"]==accepted(best,a)
  q=b.copy();q.push_uci(u);assert q.fen()==r["afterLearner"]
  if r["reply"]:assert F[(q.fen(),14,"")]["uci"]==r["reply"];q.push_uci(r["reply"])
  else:assert q.is_game_over()
  assert q.fen()==r["after"]
  if r["endpoint"]:assert (q.fen(),14,"") in F
 return {r["uci"]:r for r in rows}
roots={}
for r in cov["roots"]:
 assert r["fen"]==records[r["id"]]["fen"]
 roots[r["id"]]=verify(r)
for r in cov["branches"]:
 first=roots[r["id"]][r["first"]];b=chess.Board(first["afterLearner"])
 reply=first["reply"] if r["mode"]=="strongest" else P[(b.fen(),10)]["selected"]["uci"]
 b.push_uci(reply);assert b.fen()==r["fen"];rows=verify(r)
 for x in r["practical"]:
  f=rows[x["uci"]]["afterLearner"];b=chess.Board(f);assert P[(f,10)]["selected"]["uci"]==x["reply"];b.push_uci(x["reply"]);assert b.fen()==x["after"]
  if not b.is_game_over():assert (b.fen(),14,"") in F
# Count distinct decision roots/moves, not repeated transpositions.
unique={r["fen"]:r for r in cov["branches"]}
rootMoves=sum(len(r["rows"]) for r in cov["roots"]);secondMoves=sum(len(r["rows"]) for r in unique.values())
oldCovered=sum((r["fen"],14,"") in old and (x["uci"]==old[(r["fen"],14,"")]["uci"] or (r["fen"],14,x["uci"]) in old) and (not x["reply"] or (x["afterLearner"],14,"") in old) for r in cov["roots"] for x in r["rows"])
print("EXPANDED_AUDIT_PASS",len(extra),"new runtime facts",len(deep),"new audited facts",len(N),"new policies",rootMoves,"root decisions",oldCovered,"old covered root decisions",len(unique),"second roots",secondMoves,"second decisions",flush=True)
