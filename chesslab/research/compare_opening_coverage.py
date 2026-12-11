"""Compare local source coverage on the same disjoint held-out OTB games.

Counts position visits, not unique repertoire paths or independent pooled game counts.
Uses the canonical root at ply 5 and plies 5..29, same as the expansion stage.
"""
import collections,hashlib,io,json,urllib.request
from pathlib import Path
import chess,chess.pgn,zstandard

base="https://database.lichess.org/broadcast/"
name="lichess_db_broadcast_2026-01.pgn.zst"
files={"broadcast_1000":Path("chesslab/openings/packs/three-knights-1000.json"),
       "broadcast_10000":Path("pack-build/three-knights.json"),
       "elite":Path("chesslab/openings/databases/elite-2025-11.json")}
expected={"broadcast_1000":"fdfd2162170bb1937327dcfaff0dfede39cad3ca174113937f384f1b6d825855",
          "broadcast_10000":"56113aec1798e80914d5afbe2d616af982a798b2d41d9958f451fe27f53998a8",
          "elite":"e725cd312024904a2c6527fd927a755cb07b1c19023d0faa21e1a66448f84fa6"}
sets={}
for source,f in files.items():
    data=f.read_bytes();assert hashlib.sha256(data).hexdigest()==expected[source]
    raw=json.loads(data)
    assert not any(m["url"].endswith("/"+name) for m in raw.get("months",[]))
    field="moves" if source=="elite" else "broadcast"
    sets[source]={e["key"] for e in raw["entries"] if e[field]}
sets["broadcast_1000_elite"]=sets["broadcast_1000"]|sets["elite"]
sets["broadcast_10000_elite"]=sets["broadcast_10000"]|sets["elite"]
def get(url):
    with urllib.request.urlopen(url,timeout=120) as r:return r.read()
sums={l.split()[1].lstrip("*"):l.split()[0] for l in get(base+"sha256sums.txt").decode().splitlines() if len(l.split())==2}
payload=get(base+name)
assert hashlib.sha256(payload).hexdigest()==sums[name]=="9abf10d106a8bf5ecd41359825b3bf55c2f124c8a790a380cb98844c2cca5dca"
root=chess.Board()
for u in "e2e4 e7e5 g1f3 b8c6 b1c3".split():root.push_uci(u)
rootkey=root.epd();counts=collections.Counter();seen=set();matched=0
class Visitor(chess.pgn.GameBuilder):
    def end_headers(self):
        h=self.game.headers
        try:ok=min(int(h.get("WhiteElo","0")),int(h.get("BlackElo","0")))>=2200
        except ValueError:ok=False
        return None if ok and h.get("Result") in ("1-0","0-1","1/2-1/2") and not h.get("FEN") and h.get("Variant","Standard")=="Standard" else chess.pgn.SKIP
with io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(payload)),encoding="utf-8",errors="replace") as s:
    while (g:=chess.pgn.read_game(s,Visitor=Visitor)) is not None:
        if g.errors or not g.variations:continue
        seq=[m.uci() for m in g.mainline_moves()]
        uid=(g.headers.get("White"),g.headers.get("Black"),tuple(seq))
        if uid in seen:continue
        b=chess.Board();active=False
        for i,u in enumerate(seq[:30]):
            k=b.epd()
            if i==5 and k==rootkey:active=True;matched+=1;seen.add(uid)
            if active and not b.is_game_over():counts[(i,k)]+=1
            b.push_uci(u)
total=sum(counts.values());assert (matched,total)==(67,1556)
report={}
for label,keys in sets.items():
    by=collections.defaultdict(lambda:[0,0])
    for (ply,k),n in counts.items():
        by[ply][0]+=n;by[ply][1]+=n*(k in keys)
    hits=sum(v[1] for v in by.values())
    report[label]={"indexed":len(keys),"hits":hits,"coverage":hits/total,"by_ply":dict(sorted(by.items()))}
assert report["broadcast_10000"]["hits"]==808
print("SAME_HOLDOUT_COMPARISON",json.dumps({"games":matched,"visits":total,"source":name,"sha256":sums[name],"results":report}),flush=True)
Path("pack-build/holdout-comparison.json").write_text(json.dumps(report,indent=2)+"\n")
