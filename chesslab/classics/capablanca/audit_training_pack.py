"""Independent python-chess audit of cached facts, policy choices and complete traces."""
import json,sys,hashlib
from pathlib import Path
import chess
p=Path(sys.argv[1]);t=Path(sys.argv[2]);pack=json.loads(p.read_text());traces=json.loads(t.read_text())
assert pack["schema"]=="chapter3-cache-v1"
keys=set()
def line(fen,a):
 b=chess.Board(fen);assert b.is_valid()
 assert a["kind"] in ("cp","mate") and isinstance(a["value"],int) and "Stockfish 19" in a["version"]
 assert a["pv"][0]==a["uci"]
 for u in a["pv"]:b.push_uci(u)
for fen,depth,restrict,a in pack["facts"]:
 k=(fen,depth,restrict);assert k not in keys;keys.add(k)
 assert a["depth"]==depth and (not restrict or a["uci"]==restrict);line(fen,a)
pkeys=set();improved=changed=0
for fen,depth,a in pack["policies"]:
 k=(fen,depth);assert k not in pkeys;pkeys.add(k)
 base=a["baseline"];line(fen,base);assert base["depth"]==depth
 selected=a["selected"];assert selected in a["results"]
 for r in a["results"]:
  e=r["engine"];line(fen,e);assert e["depth"]==depth and r["uci"]==e["uci"] and e["kind"]==base["kind"]
  if e["kind"]=="cp":assert e["value"]>=base["value"]-25
  else:assert (e["value"]>0)==(base["value"]>0) and abs(e["value"]-base["value"])<=2
  assert len(r["stages"])<=2
  assert all(1<=s["accepted"]<=s["sampled"]<=3 for s in r["stages"])
  assert abs(r["pressure"]-sum(1-s["accepted"]/s["sampled"] for s in r["stages"])/2)<1e-8
 baseline=next(r for r in a["results"] if r["uci"]==base["uci"])
 assert selected["pressure"]>=baseline["pressure"]-1e-8
 changed+=selected["uci"]!=base["uci"];improved+=selected["pressure"]>baseline["pressure"]+1e-8
assert len(traces)==28 and len({(t["id"],t["depth"],t["opposition"]) for t in traces})==28
for s in traces:
 b=chess.Board(s["root"]);assert s["ended"] and s["completed"]<=s["limit"] and len(s["records"])==s["completed"]
 for r in s["records"]:
  assert b.fen()==r["root"];b.push_uci(r["uci"])
  if r["reply"]:b.push_uci(r["reply"])
  assert b.fen()==r["after"]
 assert b.fen()==s["fen"]
 if s["ended"]=="win":assert b.is_checkmate() and b.turn!=(s["side"]=="w")
 if s["ended"]=="horizon":assert s["completed"]==s["limit"]
 if s["ended"]=="educational":assert s["checkpoint"]["achieved"] and s["accepted"]==s["completed"]
print("PACK_AUDIT_PASS",len(keys),"search facts",len(pkeys),"policy roots",changed,"changed replies",improved,"improved sampled pressure",len(traces),"full trajectories",hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
