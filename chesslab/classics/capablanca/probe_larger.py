"""Bounded live tablebase audit: 4 root requests + 2 mainlines, one at a time.
Service WDL is not independently native-probed for seven-piece positions.
Every returned move and reference line is independently checked for legality."""
import json,time,urllib.request,urllib.parse,urllib.error
from pathlib import Path
import chess
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/"chapter1.json").read_text())
wdl={"win":2,"loss":-2,"draw":0,"cursed-win":1,"blessed-loss":-1}
seed={};results=[];references={};last=0
def fetch(b,mainline=False):
    global last
    time.sleep(max(0,1.2-(time.monotonic()-last)));last=time.monotonic()
    url="https://tablebase.lichess.ovh/standard"+("/mainline" if mainline else "")+"?"+urllib.parse.urlencode({"fen":b.fen()})
    req=urllib.request.Request(url,headers={"User-Agent":"ChessLab-Capablanca-bounded-audit"})
    with urllib.request.urlopen(req,timeout=25) as r:return json.load(r)
for n in (9,10):
    b=chess.Board(data["records"][n-1]["fen"]);row={"example":n}
    try:
        d=fetch(b);assert d["category"] in wdl
        moves=[]
        for x in d["moves"]:
            m=b.parse_uci(x["uci"]);assert b.san(m)==x["san"]
            v=-2 if x["checkmate"] else wdl[x["category"]]
            dtz=-1 if x["checkmate"] else x["dtz"] if x["dtz"] is not None else 0 if v==0 else None
            assert isinstance(dtz,int)
            moves.append([m.uci(),x["san"],v,dtz])
        assert len(moves)==b.legal_moves.count() and {x[0] for x in moves}=={m.uci() for m in b.legal_moves}
        assert -min(x[2] for x in moves)==wdl[d["category"]]
        seed[b.epd()]=moves;row.update(root=d["category"],legal_moves=len(moves))
        if d["category"]=="win":
            line=fetch(b,True);assert line["winner"]=="w"
            path=[]
            for x in line["mainline"]:
                m=b.parse_uci(x["uci"]);assert b.san(m)==x["san"];b.push(m);path.append(m.uci())
            assert b.is_checkmate() and b.turn==chess.BLACK
            references[str(n)]=path;row["reference_plies"]=len(path)
        results.append(row)
    except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError) as e:
        results.append({**row,"status":str(e)});break
(ROOT/"remote-seed.json").write_text(json.dumps({"version":1,"source":"Lichess standard tablebase; independently validated legal moves; service WDL/DTZ","rows":seed,"references":references},separators=(",",":"))+"\n")
print("CAPABLANCA_LARGER_PROBE",json.dumps(results),flush=True)
