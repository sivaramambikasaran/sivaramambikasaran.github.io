"""Generate a bounded, versioned Three Knights pack; broadcast stats are CC BY-SA.
The pack is a candidate artifact until independently checked and published."""
import argparse,collections,hashlib,io,json,os,sys,urllib.request
from pathlib import Path
import chess,chess.pgn,chess.engine,zstandard
ROOT="e2e4 e7e5 g1f3 b8c6 b1c3".split()
BASE="https://database.lichess.org/broadcast/"
MONTHS=["2025-"+str(i).zfill(2) for i in range(1,7)]
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,separators=(",",":"),sort_keys=True)+"\n")
def position(p):
 b=chess.Board()
 for u in p:b.push_uci(u)
 return b
def key(b):return b.epd()
def get(url,p):
 if not Path(p).exists():
  with urllib.request.urlopen(url,timeout=120) as response,open(p,"wb") as f:
   while data:=response.read(1024*1024):f.write(data)
def seed(n):
 data=Path("pack-build");data.mkdir(exist_ok=True)
 get(BASE+"sha256sums.txt",data/"sha256sums.txt")
 sums={line.split()[1].lstrip("*"):line.split()[0] for line in (data/"sha256sums.txt").read_text().splitlines() if len(line.split())==2}
 root=key(position(ROOT)); stats=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,0])); paths={};seen=set();sources=[];qualified=matched=0
 class Visitor(chess.pgn.GameBuilder):
  def end_headers(self):
   h=self.game.headers
   try:ok=min(int(h.get("WhiteElo","0")),int(h.get("BlackElo","0")))>=2200
   except ValueError:ok=False
   return None if ok and h.get("Result") in ("1-0","1/2-1/2","0-1") and h.get("Variant","Standard")=="Standard" and not h.get("FEN") else chess.pgn.SKIP
 months=MONTHS if n<=1000 else [f"{year}-{month:02d}" for year in (2024,2025) for month in range(1,13)]
 for month in months:
  name=f"lichess_db_broadcast_{month}.pgn.zst";f=data/name;get(BASE+name,f)
  sha=digest(f);assert sums.get(name)==sha,(name,sha,sums.get(name))
  sources.append({"url":BASE+name,"sha256":sha})
  with open(f,"rb") as raw,io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(raw),encoding="utf-8",errors="replace") as stream:
   while (g:=chess.pgn.read_game(stream,Visitor=Visitor)) is not None:
    if g.errors or not g.variations:continue
    qualified+=1;seq=[m.uci() for m in g.mainline_moves()]
    # Deduplicate exact game move sequence + players; count each position once/game.
    uid=(g.headers.get("White"),g.headers.get("Black"),tuple(seq))
    if uid in seen:continue
    b=chess.Board();active=False;pergame=set();outcome=("1-0","1/2-1/2","0-1").index(g.headers["Result"])
    for i,u in enumerate(seq[:30]):
     k=key(b)
     if i==5 and k==root:active=True
     if active and not b.is_game_over() and k not in pergame:
      pergame.add(k);stats[k][u][outcome]+=1
      p=seq[:i]
      if k not in paths or (len(p),p)<(len(paths[k]),paths[k]):paths[k]=p
     b.push_uci(u)
    if active:seen.add(uid);matched+=1
  print("BROADCAST_MONTH",month,"matched",matched,"positions",len(paths),flush=True)
 # Observed positions first; rank by support then shallower ply. Engine-guided
 # expansion on missing candidates uses actual depth-10 MultiPV, not invented moves.
 ordered=sorted(paths,key=lambda k:(-sum(sum(v) for v in stats[k].values()),len(paths[k]),k))
 chosen=ordered[:n]
 if len(chosen)<n:
  eng=chess.engine.SimpleEngine.popen_uci(os.environ["STOCKFISH"])
  eng.configure({"Threads":1,"Hash":64})
  q=collections.deque(chosen)
  try:
   while len(chosen)<n and q:
    k=q.popleft();p=paths[k];b=position(p)
    if len(p)>=29:continue
    for x in eng.analyse(b,chess.engine.Limit(depth=10),multipv=min(3,b.legal_moves.count())):
     u=x["pv"][0].uci();child=p+[u];c=position(child);ck=key(c)
     if ck in paths or c.is_game_over():continue
     paths[ck]=child;chosen.append(ck);q.append(ck)
     if len(chosen)==n:break
  finally:eng.quit()
 assert len(chosen)==n,(len(chosen),n)
 entries=[]
 for k in chosen:
  rows=[{"uci":u,"white":v[0],"draws":v[1],"black":v[2]} for u,v in sorted(stats[k].items())]
  entries.append({"key":k,"path":paths[k],"broadcast":rows})
 manifest={"schema":1,"opening":"Three Knights","root":ROOT,"maxPly":30,"source":"Lichess Broadcast","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0/","attribution":"Lichess official broadcasts (database.lichess.org), filtered and aggregated by ChessLab","ratingFilter":"Both recorded Elo >= 2200","months":sources,"qualified":qualified,"matched":matched,"observedPositions":len(stats),"entries":entries}
 dump(data/"seed.json",manifest);print("SEED_PASS",n,"matched games",matched,"observed selected",sum(bool(x["broadcast"]) for x in entries),flush=True)
def analyze(shard,shards,depth):
 data=Path("pack-build");seed=json.loads((data/"seed.json").read_text())
 eng=chess.engine.SimpleEngine.popen_uci(os.environ["STOCKFISH"],timeout=180)
 eng.configure({"Threads":1,"Hash":128})
 out=[];reused=0
 previous=Path("chesslab/openings/packs/three-knights-1000.json")
 old={}
 if previous.exists():
  pack=json.loads(previous.read_text())
  if pack["depth"]==depth and pack["engineSha256"]==digest(os.environ["STOCKFISH"]):
   old={e["key"]:e for e in pack["entries"]}
 try:
  for i,e in enumerate(seed["entries"]):
   if i%shards!=shard:continue
   b=position(e["path"]);assert key(b)==e["key"] and len(e["path"])<30
   n=min(3,b.legal_moves.count())
   # Reuse only exact original move history and engine build/depth.
   prior=old.get(e["key"])
   if prior and prior["path"]==e["path"] and len(prior["engine"])==n:
    out.append({"key":e["key"],"engine":prior["engine"]});reused+=1
    continue
   result=eng.analyse(b,chess.engine.Limit(depth=depth),multipv=n,game=object())
   rows=[]
   for rank,x in enumerate(result,1):
    assert x["depth"]>=depth and not x.get("lowerbound") and not x.get("upperbound")
    score=x["score"].pov(b.turn);kind="mate" if score.is_mate() else "cp";value=score.mate() if kind=="mate" else score.score()
    pv=[m.uci() for m in x["pv"]]
    rows.append({"uci":pv[0],"rank":rank,"depth":x["depth"],"kind":kind,"value":value,"pv":pv,"version":eng.id["name"]})
   assert len(rows)==n
   out.append({"key":e["key"],"engine":rows})
   print("ANALYSED",i,"depth",depth,flush=True)
 finally:eng.quit()
 print("SHARD_PASS",shard,"positions",len(out),"reused",reused,flush=True)
 dump(data/f"shard-{shard}.json",{"engineSha256":digest(os.environ["STOCKFISH"]),"depth":depth,"rows":out,"reused":reused})
def merge(shards,depth):
 data=Path("pack-build");seed=json.loads((data/"seed.json").read_text());allrows={};hashes=set()
 for i in range(shards):
  x=json.loads((data/f"shard-{i}.json").read_text());assert x["depth"]==depth;hashes.add(x["engineSha256"])
  for e in x["rows"]:assert e["key"] not in allrows;allrows[e["key"]]=e["engine"]
 assert len(hashes)==1 and len(allrows)==len(seed["entries"])
 for e in seed["entries"]:e["engine"]=allrows[e["key"]]
 seed["engineSha256"]=hashes.pop();seed["depth"]=depth;seed["count"]=len(seed["entries"])
 dump(data/"three-knights.json",seed)
 print("PACK_MERGE_PASS",seed["count"],depth,digest(data/"three-knights.json"),flush=True)
p=argparse.ArgumentParser();p.add_argument("action",choices=["seed","analyze","merge"]);p.add_argument("--count",type=int,default=1000);p.add_argument("--depth",type=int,default=24);p.add_argument("--shard",type=int,default=0);p.add_argument("--shards",type=int,default=20);a=p.parse_args()
if a.action=="seed":
 assert a.count in (1000,10000)
 seed(a.count)
elif a.action=="analyze":analyze(a.shard,a.shards,a.depth)
else:merge(a.shards,a.depth)
