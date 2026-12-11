"""Targeted exact reference paths, not a bulk tablebase mirror.
Native Syzygy first; sequential bounded service queries only for missing facts.
Keep service provenance separate. Validate complete move lists and formal games.
"""
import hashlib,json,time,sys,urllib.request,urllib.parse
from pathlib import Path
import chess,chess.syzygy,chess.pgn
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/"chapter1.json").read_text())
base=json.loads((ROOT/"local-facts.json").read_text())["rows"]
native={};service={};paths={};reply={};references=[]
MAX_REQUESTS=144
requests=0;last=0
wdl={"win":2,"loss":-2,"draw":0,"cursed-win":1,"blessed-loss":-1}
def validate(b,a):
    assert len(a)==b.legal_moves.count() and len(a)==len({x[0] for x in a})
    assert {x[0] for x in a}=={m.uci() for m in b.legal_moves}
    for u,s,w,d in a:
        m=b.parse_uci(u)
        assert b.san(m)==s and w in (-2,-1,0,1,2) and isinstance(d,int)
def native_facts(tb,b):
    a=[]
    try:
        for m in b.legal_moves:
            s=b.san(m);b.push(m)
            try:a.append([m.uci(),s,tb.probe_wdl(b),tb.probe_dtz(b)])
            finally:b.pop()
    except chess.syzygy.MissingTableError:return None
    validate(b,a);return a
def remote_facts(b):
    global requests,last
    if requests>=MAX_REQUESTS:raise RuntimeError("Targeted request budget exhausted")
    time.sleep(max(0,1.2-(time.monotonic()-last)));last=time.monotonic();requests+=1
    q=urllib.parse.urlencode({"fen":b.epd()+" 0 1"})
    req=urllib.request.Request("https://tablebase.lichess.ovh/standard?"+q,headers={"User-Agent":"ChessLab-Capablanca-targeted-reference-audit"})
    with urllib.request.urlopen(req,timeout=25) as res:d=json.load(res)
    a=[]
    for x in d["moves"]:
        v=-2 if x["checkmate"] else wdl[x["category"]]
        dtz=-1 if x["checkmate"] else x["dtz"] if x["dtz"] is not None else 0 if v==0 else None
        assert isinstance(dtz,int)
        a.append([x["uci"],x["san"],v,dtz])
    validate(b,a);assert -min(x[2] for x in a)==wdl[d["category"]]
    return a
def facts(tb,b):
    k=b.epd()
    if k in base:return base[k]
    if k in native:return native[k]
    if k in service:return service[k]
    a=native_facts(tb,b)
    if a is not None:native[k]=a;return a
    a=remote_facts(b);service[k]=a;return a
def cached(b):
    k=b.epd()
    return base.get(k) or native.get(k) or service.get(k)
def rank(b,x):
    # White wins. White makes progress, Black maximizes DTZ among equal outcomes.
    return (0 if b.turn and b.is_zeroing(chess.Move.from_uci(x[0])) else 1,
            abs(x[3]) if b.turn else -abs(x[3]))
def pressure(b,x):
    b.push_uci(x[0])
    try:
        a=cached(b)
        if not a:return 0.0
        best=min(y[2] for y in a)
        return 1-sum(y[2]==best for y in a)/len(a)
    finally:b.pop()
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
    for n in (3,7,8,9,10):
        r=data["records"][n-1];b=chess.Board(r["fen"])
        game=chess.pgn.Game();game.setup(b);game.headers.update({"Event":f"ChessLab exact modern reference {n}","Result":"1-0"})
        node=game;path=[]
        for ply in range(150):
            if b.is_game_over(claim_draw=True):break
            a=facts(tb,b);validate(b,a)
            best=min(x[2] for x in a);assert best==(-2 if b.turn else 2),(n,ply,b.fen(),best)
            eligible=[x for x in a if x[2]==best];tier=min(rank(b,x) for x in eligible)
            candidates=[x for x in eligible if rank(b,x)==tier]
            if not b.turn:
                choice=min(candidates,key=lambda x:(-pressure(b,x),x[0]))
                prior=reply.get(b.epd())
                if prior:choice=next(x for x in candidates if x[0]==prior)
                reply[b.epd()]=choice[0]
            else:choice=min(candidates,key=lambda x:x[0])
            m=b.parse_uci(choice[0]);node=node.add_variation(m);b.push(m);path.append(choice[0])
        assert b.is_checkmate() and not b.turn,(n,len(path),b.fen())
        paths[str(n)]=path;references.append(str(game))
        print("CAPABLANCA_MODERN_REFERENCE",n,len(path),"requests",requests,flush=True)
    for k,a in native.items():
        b=chess.Board(k+" 0 1");validate(b,a)
        for u,s,w,d in a:
            b.push_uci(u);assert (w,d)==(tb.probe_wdl(b),tb.probe_dtz(b));b.pop()
    for k,a in service.items():validate(chess.Board(k+" 0 1"),a)
out={"version":1,"source":"Native Syzygy where available; Lichess exact WDL/DTZ for missing material, independent legal-list verification","baseSha256":hashlib.sha256((ROOT/"local-facts.json").read_bytes()).hexdigest(),"native":native,"service":service,"reply":reply,"paths":paths,"requests":requests}
(ROOT/"reference-facts.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
(ROOT/"modern-reference.pgn").write_text("\n\n".join(references)+"\n")
print("CAPABLANCA_REFERENCE_PACK_PASS",json.dumps({"native":len(native),"service":len(service),"moves":sum(map(len,native.values()))+sum(map(len,service.values())),"references":{k:len(v) for k,v in paths.items()},"requests":requests}),flush=True)
