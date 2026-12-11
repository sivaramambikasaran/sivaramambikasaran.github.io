"""Build compact per-example supplements from independently audited expansion.
Every relevant runtime fact is retained; no overlap with published baseline."""
import json,sys,hashlib
from pathlib import Path
D=Path(__file__).parent;T=Path(sys.argv[1])
pack=json.loads((T/"chapter3-expanded-pack.json").read_text());cov=json.loads((T/"chapter3-expanded-coverage.json").read_text())
dest=D/"cache3";dest.mkdir(exist_ok=True)
index=[]
for r in cov["roots"]:
 rid=r["id"];roots=[r]+[b for b in cov["branches"] if b["id"]==rid]
 fens=set()
 for b in roots:
  fens.add(b["fen"])
  for m in b["rows"]:fens.update((m["afterLearner"],m["after"]))
  for m in b.get("practical",[]):fens.add(m["after"])
 ext={"schema":pack["schema"],"facts":[x for x in pack["facts"] if x[0] in fens],"policies":[x for x in pack["policies"] if x[0] in fens]}
 path=dest/(rid+".json");path.write_text(json.dumps(ext,separators=(",",":"))+"\n")
 index.append({"id":rid,"facts":len(ext["facts"]),"policies":len(ext["policies"]),"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
 print("SHARD",rid,len(ext["facts"]),len(ext["policies"]),path.stat().st_size,flush=True)
(dest/"manifest.json").write_text(json.dumps({"schema":"chapter3-expanded-shards-v1","shards":index},indent=2)+"\n")
