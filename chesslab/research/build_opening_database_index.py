"""Build a private, source-separated 30-ply opening index from lawfully obtained PGNs.
python build_opening_database_index.py --source lumbra --attribution "Lumbra's Gigabase, Michael Jansen, CC BY-NC 4.0" --output lumbra.json file.pgn
No source PGNs are uploaded. Do not publish restricted indexes."""
import argparse,collections,hashlib,json
from pathlib import Path
import chess,chess.pgn
p=argparse.ArgumentParser()
p.add_argument("--source",choices=["lumbra","pgnmentor","elite"],required=True)
p.add_argument("--attribution",required=True)
p.add_argument("--output",required=True)
p.add_argument("--all-openings",action="store_true")
p.add_argument("files",nargs="+")
a=p.parse_args()
root=chess.Board()
for u in "e2e4 e7e5 g1f3 b8c6 b1c3".split():root.push_uci(u)
rootkey=root.epd();stats=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,0]));paths={};seen=set();games=0
for filename in a.files:
 with open(filename,encoding="utf-8",errors="replace") as f:
  while (g:=chess.pgn.read_game(f)) is not None:
   h=g.headers
   if g.errors or h.get("FEN") or h.get("Variant","Standard")!="Standard" or h.get("Result") not in ("1-0","1/2-1/2","0-1"):continue
   seq=[m.uci() for m in g.mainline_moves()]
   if len(seq)<6 and not a.all_openings:continue
   if a.source=="elite":
    try:r=sorted([int(h["WhiteElo"]),int(h["BlackElo"])])
    except (ValueError,KeyError):continue
    if r[0]<2300 or r[1]<2500 or "bullet" in h.get("Event","").lower():continue
   if not a.all_openings:
    b=chess.Board()
    for u in seq[:5]:b.push_uci(u)
    if b.epd()!=rootkey:continue
   uid=h.get("LichessURL") if a.source=="elite" else None
   uid=uid or (h.get("White"),h.get("Black"),tuple(seq))
   if uid in seen:continue
   seen.add(uid);games+=1
   b=chess.Board();pergame=set();result=("1-0","1/2-1/2","0-1").index(h["Result"])
   for i,u in enumerate(seq[:30]):
    k=b.epd()
    if (a.all_openings or i>=5) and k not in pergame and not b.is_game_over():
     pergame.add(k);stats[k][u][result]+=1
     if k not in paths or (len(seq[:i]),seq[:i])<(len(paths[k]),paths[k]):paths[k]=seq[:i]
    b.push_uci(u)
assert games and paths
# Keep the most-supported positions within the browser import budget.
keys=sorted(paths,key=lambda k:(-sum(sum(x) for x in stats[k].values()),len(paths[k]),k))[:100000]
entries=[{"key":k,"path":paths[k],"moves":[{"uci":u,"white":v[0],"draws":v[1],"black":v[2]} for u,v in sorted(stats[k].items())]} for k in keys]
raw={"schema":1,"maxPly":30,"source":a.source,"attribution":a.attribution,"games":games,"entries":entries}
output=Path(a.output);output.write_text(json.dumps(raw,separators=(",",":"))+"\n")
assert output.stat().st_size<=25_000_000,"Reduce corpus or position budget"
print("DATABASE_INDEX_PASS",a.source,games,len(entries),hashlib.sha256(output.read_bytes()).hexdigest())
