"""Bounded live Masters discovery probe at deeper positions absent from both local packs.
These are public held-out sample paths, never the user's personal repertoire.
Masters is a live corpus and may overlap the test games; report discovery, not
independent predictive generalization. Do not save/redistribute remote rows."""
import collections,hashlib,io,json,time,urllib.parse,urllib.request,urllib.error
from pathlib import Path
import chess,chess.pgn,zstandard

def get(url,timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"ChessLab-opening-coverage-audit"}),timeout=timeout) as r:
        return r.read()

sources=[("chesslab/openings/packs/three-knights-10000.json","56113aec1798e80914d5afbe2d616af982a798b2d41d9958f451fe27f53998a8","broadcast"),
         ("chesslab/openings/databases/elite-2025-11.json","e725cd312024904a2c6527fd927a755cb07b1c19023d0faa21e1a66448f84fa6","moves")]
keys=set()
for file,sha,field in sources:
    raw=Path(file).read_bytes();assert hashlib.sha256(raw).hexdigest()==sha
    keys.update(e["key"] for e in json.loads(raw)["entries"] if e[field])
assert len(keys)==33030
name="lichess_db_broadcast_2026-01.pgn.zst"
payload=get("https://database.lichess.org/broadcast/"+name)
assert hashlib.sha256(payload).hexdigest()=="9abf10d106a8bf5ecd41359825b3bf55c2f124c8a790a380cb98844c2cca5dca"
pilot=chess.Board()
for u in "e2e4 e7e5 g1f3 b8c6 b1c3".split():pilot.push_uci(u)
root=pilot.epd();missing=collections.defaultdict(dict);seen=set();matched=0
class Visitor(chess.pgn.GameBuilder):
    def end_headers(self):
        h=self.game.headers
        try:ok=min(int(h.get("WhiteElo","0")),int(h.get("BlackElo","0")))>=2200
        except ValueError:ok=False
        return None if ok and h.get("Result") in ("1-0","0-1","1/2-1/2") and not h.get("FEN") and h.get("Variant","Standard")=="Standard" else chess.pgn.SKIP
with io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(payload)),encoding="utf-8",errors="replace") as stream:
    while (game:=chess.pgn.read_game(stream,Visitor=Visitor)) is not None:
        if game.errors or not game.variations:continue
        seq=tuple(m.uci() for m in game.mainline_moves())
        uid=(game.headers.get("White"),game.headers.get("Black"),seq)
        if uid in seen:continue
        b=chess.Board();active=False
        for i,u in enumerate(seq[:30]):
            key=b.epd()
            if i==5 and key==root:active=True;seen.add(uid);matched+=1
            if active and 22<=i<=29 and not b.is_game_over() and key not in keys:
                missing[i].setdefault(key,seq[:i])
            b.push_uci(u)
assert matched==67
# One deterministic uncovered position per ply, no repeated FEN.
selected=[];used=set()
for ply in range(22,30):
    key=next(k for k in sorted(missing[ply]) if k not in used)
    used.add(key);selected.append((ply,key,missing[ply][key]))
assert len(selected)==8
results=[];blocked=False
for ply,key,path in selected:
    b=chess.Board()
    for u in path:b.push_uci(u)
    assert b.epd()==key and key not in keys
    record={"ply":ply,"move":ply//2+1,"local_hit":False}
    if blocked:
        results.append({**record,"status":"not attempted"});continue
    started=time.monotonic()
    try:
        query=urllib.parse.urlencode({"fen":b.fen(),"moves":256,"topGames":0})
        raw=json.loads(get("https://explorer.lichess.ovh/masters?"+query,timeout=15))
        count=lambda x:sum(int(x[k]) for k in ("white","draws","black"))
        total=count(raw);legal={}
        for m in raw["moves"]:
            mv=b.parse_uci(m["uci"])
            assert mv in b.legal_moves and 0<=count(m)<=total
            key=mv.uci();n=count(m)
            assert key not in legal or legal[key]==n
            legal[key]=n
        found=min(3,sum(v>0 for v in legal.values()))
        record.update(status="hit" if found else "empty",games=total,top_three=found)
    except urllib.error.HTTPError as e:
        record.update(status="HTTP "+str(e.code))
        if e.code in (401,403,429):blocked=True
    except (urllib.error.URLError,TimeoutError) as e:
        record.update(status="network unavailable")
        blocked=True
    record["seconds"]=round(time.monotonic()-started,3)
    results.append(record)
    time.sleep(max(0,1.2-(time.monotonic()-started)))
summary={"sample":"January 2026 OTB, one deterministic local miss per ply 22–29","positions":len(selected),"hits":sum(r["status"]=="hit" for r in results),"empty":sum(r["status"]=="empty" for r in results),"requests":sum(r["status"]!="not attempted" for r in results),"verified_top_three_candidates":sum(r.get("top_three",0) for r in results),"results":results}
print("DEEP_LIVE_DISCOVERY_PROBE",json.dumps(summary),flush=True)
Path("deep-coverage-probe.json").write_text(json.dumps(summary,indent=2)+"\n")
