"""Read-only ChessDB browser-origin feasibility, then 100 distinct pilot positions.
No provider data published; aggregate report only."""
import json,time,statistics,functools,http.server,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
import chess
ROOT=Path(__file__).resolve().parents[1]
PILOT="e2e4 e7e5 g1f3 b8c6 b1c3".split()
# Stratified deterministic breadth-first sample: legal branches, not cherry-picked hits.
queue=[PILOT]; paths=[];seen=set()
while queue and len(paths)<100:
    p=queue.pop(0); b=chess.Board()
    for u in p:b.push_uci(u)
    key=b.epd()
    if key in seen or b.is_game_over():continue
    seen.add(key);paths.append(p)
    moves=sorted(b.legal_moves,key=lambda m:(not b.is_capture(m),not b.gives_check(m),m.uci()))
    for m in moves[:8]:queue.append(p+[m.uci()])
assert len(paths)==100
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        live=browser.new_page()
        live.goto("https://sivaramambikasaran.com/chesslab/openings/?manual=1")
        probe=live.evaluate("""async()=>{let out=[];for(const host of ['https://www.chessdb.cn','https://chessdb.cn']){const u=new URL(host+'/cdb.php');u.search=new URLSearchParams({action:'queryall',board:'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R b KQkq - 3 3',learn:'0',showall:'0',json:'1'});let t=performance.now();try{const r=await fetch(u,{signal:AbortSignal.timeout(4500),credentials:'omit'});out.push({host,ok:r.ok,status:r.status,ms:performance.now()-t,body:(await r.text()).slice(0,3000)})}catch(e){out.push({host,error:String(e),ms:performance.now()-t})}}return out}""")
        print("CHESSDB_PUBLIC_ORIGIN_PROBE",json.dumps(probe),flush=True)
        available=next((x for x in probe if x.get("ok") and x.get("body","").startswith("{")),None)
        # Verify HTTP independently; if CORS blocked report without bypassing public browser.
        if not available:
            import urllib.request,urllib.parse
            for host in ["https://www.chessdb.cn","https://chessdb.cn"]:
                u=host+"/cdb.php?"+urllib.parse.urlencode(dict(action="queryall",board=chess.Board().fen(),learn=0,showall=0,json=1))
                try:
                    with urllib.request.urlopen(urllib.request.Request(u,headers={"Origin":"https://sivaramambikasaran.com","User-Agent":"ChessLab/1.0 read-only compatibility audit"}),timeout=6) as response:
                        print("CHESSDB_HTTP_PROBE",host,response.status,response.headers.get("Access-Control-Allow-Origin"),response.read(1500).decode(errors="replace"),flush=True)
                except Exception as e:print("CHESSDB_HTTP_PROBE",host,str(e),flush=True)
            print("CHESSDB_BROWSER_GATE_BLOCKED; no bulk requests; no cloud default",flush=True)
        else:
            print("CHESSDB_BROWSER_GATE_REACHABLE",available["host"],flush=True)
        page=browser.new_page()
        page.goto(f"http://127.0.0.1:{server.server_port}/openings/?manual=1")
        result=[]
        for i,p in enumerate(paths):
            b=chess.Board()
            for u in p:b.push_uci(u)
            sf=page.evaluate("""async p=>{const {analyze}=await import('./sources.mjs?v=reply5');const t=performance.now(),r=await analyze(p,{depth:12});return {ms:performance.now()-t,rows:r.map(x=>({uci:x.uci,score:x.value,kind:x.kind,pv:x.pv}))}}""",p)
            for m in sf["rows"]:
                trial=b.copy()
                for u in m["pv"]:trial.push_uci(u)
            item={"engine_ms":sf["ms"],"cloud":False}
            if available:
                # Sequential and spaced read-only probes, stop on throttling/error.
                cloud=live.evaluate("""async({host,fen})=>{const u=new URL(host+'/cdb.php');u.search=new URLSearchParams({action:'queryall',board:fen,learn:'0',showall:'0',json:'1'});const t=performance.now();try{const r=await fetch(u,{signal:AbortSignal.timeout(3000),credentials:'omit'});return {status:r.status,ms:performance.now()-t,body:await r.json()}}catch(e){return {error:String(e)}}}""",{"host":available["host"],"fen":b.fen()})
                if cloud.get("status")!=200:
                    print("CHESSDB_BENCHMARK_STOP",i,cloud.get("status"),cloud.get("error"),flush=True);available=None
                else:
                    raw=cloud["body"]; moves=raw.get("moves",[]) if isinstance(raw,dict) else []
                    valid=[]
                    for row in moves:
                        u=row.get("uci",row.get("move"));score=row.get("score")
                        aliases={"e8h8":"e8g8","e8a8":"e8c8","e1h1":"e1g1","e1a1":"e1c1"}
                        try:
                            m=chess.Move.from_uci(u)
                            if m not in b.legal_moves:m=chess.Move.from_uci(aliases.get(u,u))
                            assert m in b.legal_moves
                        except Exception:continue
                        if isinstance(score,int) and abs(score)<10000:valid.append((m.uci(),score))
                    if len({u for u,s in valid})>=3:
                        best=sorted(dict(valid).items(),key=lambda x:(-x[1],x[0]))[:3]
                        item.update(cloud=True,cloud_ms=cloud["ms"],overlap=len(set(u for u,s in best)&set(x["uci"] for x in sf["rows"])),ordered=all(valid[j][1]>=valid[j+1][1] for j in range(len(valid)-1)))
                    time.sleep(1.1)
            result.append(item)
            if (i+1)%20==0:print("BENCHMARK_PROGRESS",i+1,flush=True)
        def stats(xs):
            xs=sorted(xs);return {"n":len(xs),"p50_ms":round(statistics.median(xs),2),"p95_ms":round(xs[int(.95*(len(xs)-1))],2),"p99_ms":round(xs[int(.99*(len(xs)-1))],2)} if xs else {"n":0}
        print("REALTIME_BENCHMARK",json.dumps({"positions":len(result),"stockfish":stats([x["engine_ms"] for x in result]),"chessdb":stats([x["cloud_ms"] for x in result if x["cloud"]]),"mean_top3_overlap":statistics.mean([x["overlap"] for x in result if x["cloud"]]) if any(x["cloud"] for x in result) else None,"ordered_count":sum(x.get("ordered",False) for x in result)}),flush=True)
        browser.close()
