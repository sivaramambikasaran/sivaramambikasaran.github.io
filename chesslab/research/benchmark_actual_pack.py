"""Measure held-out broadcast coverage and actual browser move latency."""
import argparse,collections,functools,hashlib,http.server,io,json,statistics,threading,time,urllib.request
from pathlib import Path
import chess,chess.pgn,zstandard
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument("--live",action="store_true");p.add_argument("--skip-coverage",action="store_true");p.add_argument("--pack",default="chesslab/openings/packs/three-knights-1000.json");p.add_argument("--heldout",default="2025-07");p.add_argument("--official",action="store_true");p.add_argument("--require-under-100",action="store_true");a=p.parse_args()
f=Path(a.pack);raw=json.loads(f.read_text());keys={x["key"]:x for x in raw["entries"]}
assert raw["count"]==len(keys) and raw["count"] in (1000,10000)
ROOT=Path("chesslab").resolve()
def get(url):
 with urllib.request.urlopen(url,timeout=120) as r:return r.read()
# July 2025 is outside the January-June training corpus.
base="https://database.lichess.org/broadcast/";name=f"lichess_db_broadcast_{a.heldout}.pgn.zst"
if not a.skip_coverage:
 assert not any(m["url"].endswith("/"+name) for m in raw["months"]), "Held-out archive overlaps training corpus"
 sums={l.split()[1].lstrip("*"):l.split()[0] for l in get(base+"sha256sums.txt").decode().splitlines() if len(l.split())==2}
 payload=get(base+name);assert hashlib.sha256(payload).hexdigest()==sums[name]
 root=chess.Board()
 for u in raw["root"]:root.push_uci(u)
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
 assert matched and counts
 by=collections.defaultdict(lambda:[0,0])
 for (ply,k),n in counts.items():
  by[ply][0]+=n;by[ply][1]+=n*(k in keys and bool(keys[k]["broadcast"]))
 total=sum(n for n in counts.values());hit=sum(n for (ply,k),n in counts.items() if k in keys and keys[k]["broadcast"])
 print("HELDOUT_COVERAGE",json.dumps({"source":name,"sha256":sums[name],"games":matched,"visits":total,"hits":hit,"coverage":hit/total,"by_ply":dict(sorted(by.items()))}),flush=True)
def quant(v):
 v=sorted(v);return {"n":len(v),"p50":round(statistics.median(v),2),"p95":round(v[__import__("math").ceil(.95*len(v))-1],2),"p99":round(v[__import__("math").ceil(.99*len(v))-1],2),"max":round(max(v),2),"under100":sum(x<100 for x in v)}
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
baseurl="https://sivaramambikasaran.com/chesslab/" if a.live else f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
 browser=pw.chromium.launch();page=browser.new_page(viewport={"width":1440,"height":1000});errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
 external=[]
 page.route("https://explorer.lichess.ovh/**",lambda route:(external.append(route.request.url),route.abort()))
 page.goto(baseurl+"openings/?manual=1",wait_until="networkidle")
 page.wait_for_function("document.querySelectorAll('#board button').length===64")
 # Install exactly the published file through the user-facing importer.
 page.locator("#pack-import").evaluate("(e)=>e.closest('details').open=true")
 started=time.monotonic()
 if a.live or a.official:page.locator("#pack-download-expanded" if raw["count"]==10000 else "#pack-download").click()
 else:page.locator("#pack-import").set_input_files(str(f.resolve()))
 page.wait_for_function("(n)=>document.querySelector('#pack-status').textContent.includes(n+' validated positions')",arg=str(raw["count"]),timeout=600000)
 install_seconds=time.monotonic()-started
 page.locator("#analysis-mode").select_option("hybrid")
 page.locator(".database-settings").evaluate("(e)=>e.open=true")
 for id in ("masters","classic","lumbra","pgnmentor","elite","online"):page.locator("#db-"+id).uncheck()
 page.locator("#db-broadcast").check()
 started=time.monotonic()
 page.reload(wait_until="networkidle")
 page.wait_for_function("document.querySelector('#pack-status').textContent.includes('saved locally')",timeout=600000)
 restore_seconds=time.monotonic()-started
 print("PACK_INSTALL_RESTORE",json.dumps({"count":raw["count"],"official":a.official or a.live,"install_seconds":round(install_seconds,3),"restore_seconds":round(restore_seconds,3)}),flush=True)
 assert page.locator("#db-broadcast").is_checked()
 page.evaluate("""()=>{window.opponentOptionInsertions=0;const target=document.querySelector('#recommendations');const append=target.append.bind(target);target.append=(...nodes)=>{const owner=document.querySelector('#color').value;const turn=document.querySelector('#turn').textContent.toLowerCase();if(!turn.startsWith(owner+' to move'))window.opponentOptionInsertions+=nodes.length;return append(...nodes)}}""")
 # Stratify over all available ply levels and both sides, using actual pack paths.
 candidates=collections.defaultdict(list)
 for e in raw["entries"]:
  if e["broadcast"]:candidates[len(e["path"])].append(e)
 sample=[]
 for ply,rows in sorted(candidates.items()):
  take=min(4,len(rows))
  sample.extend(rows[(i*len(rows))//take] for i in range(take))
 times=[];paints=[];bycolor=collections.defaultdict(list)
 for e in sample:
  color="white" if len(e["path"])%2 else "black"
  result=page.evaluate("""async({path,color})=>{
   const $=id=>document.getElementById(id);$('auto').checked=false;
   $('color').value=color;$('color').dispatchEvent(new Event('change'));$('pilot').click();
   for(const u of path.slice(5)){$('custom').value=u;$('add').click()}
   const before=$('history').textContent,fen=$('fen').textContent;
   const t=performance.now();$('opponent-play').click();
   while($('history').textContent===before&&performance.now()-t<5000)await new Promise(r=>setTimeout(r,1));
   const ms=performance.now()-t;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
   return {ms,paintMs:performance.now()-t,fen,before,after:$('history').textContent,reply:$('last-reply').textContent}
  }""",{"path":e["path"],"color":color})
  assert result["fen"].split()[:4]==e["key"].split(),result
  assert result["after"]!=result["before"] and "Engine + Broadcast 2200+ union" in result["reply"],result
  times.append(result["ms"]);paints.append(result["paintMs"]);bycolor[color].append(result["ms"])
 assert page.evaluate("window.opponentOptionInsertions")==0
 print("ACTUAL_PACK_OPPONENT_OPTIONS_NEVER_INSERTED_PASS",flush=True)
 assert not external,external
 assert not errors,errors
 print("ACTUAL_PACK_BROWSER_LATENCY",json.dumps({"live":a.live,"all":quant(times),"paint_proxy":quant(paints),"by_color":{k:quant(v) for k,v in bycolor.items()},"external_requests":len(external)}),flush=True)
 if a.require_under_100:assert len(times)>=90 and max(times)<100 and quant(paints)["p95"]<100,(quant(times),quant(paints))
 browser.close()
server.shutdown()
