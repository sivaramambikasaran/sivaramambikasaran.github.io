"""Stage policy-5 references using the same tactical kernel as the browser.

Only publish after every exercise passes the outcome and terminal audit.
Failure reports retain root IDs and explicit reasons; the current corpus is
never overwritten by this staging process.
"""
import argparse, collections, json, subprocess
from fractions import Fraction
from pathlib import Path
import chess, chess.syzygy
from generate import analyze, terminal, fen
from human import pressure, evidence
from test_tactical import call
ROOT=Path(__file__).resolve().parent
def rank(choice,meta):
    m,san,v,d,z=choice
    dist,end,good,total,repeats,check,active,support,retained,material,tactics=meta
    return (-v,-tactics,-retained,-active,-material,-dist if v<0 else dist if v>0 else 0,end,Fraction(good,total) if total else Fraction(1),good,repeats,-support,-check,m.uci())
def ranked(b,tb,proc):
    opts=analyze(b,tb)
    if b.turn:return [(x,None) for x in opts]
    v=max(x[2] for x in opts)
    eligible=[x[0].uci() for x in opts if x[2]==v]
    scores={x["uci"]:x["score"] for x in call(proc,fen=fen(b),moves=eligible)} if len(eligible)>1 else {}
    out=[]
    for x in opts:
        _,meta=pressure(b,tb,x)
        out.append((x,meta+[scores.get(x[0].uci(),0)]))
    return sorted(out,key=lambda a:rank(*a))
def rebuild(r,tb,proc):
    b=chess.Board(r["fen"]);goal=r["objective"];states=[];pv=[]
    for i in range(500):
        end=terminal(b)
        if end:break
        choices=ranked(b,tb,proc)
        m,san,v,d,z=choices[0][0]
        if v!=(goal if b.turn else -goal):raise ValueError(f"outcome mismatch {fen(b)}: {v}")
        states.append([fen(b),m.uci(),[[a.uci(),s,x,meta] for (a,s,x,_,_),meta in choices]])
        pv.append(m.uci());b.push(m)
    else:raise ValueError("line did not terminate")
    if bool(b.is_checkmate())!=bool(goal):raise ValueError("incorrect terminal outcome")
    n=dict(r,pv=pv,states=states,end=end);n["humanEvidence"]=evidence(n)
    # A both-queen label must still hold in the regenerated reference.
    if n.get("raceEvidence",{}).get("kind")=="both-queen" and not n["humanEvidence"]["bothQueen"]:n.pop("raceEvidence")
    return n
def main():
    p=argparse.ArgumentParser();p.add_argument("tables");p.add_argument("--output",default="staged-tactical");a=p.parse_args()
    m=json.loads((ROOT/"manifest.json").read_text())
    rows=[r for f in m["files"] for r in json.loads((ROOT/f).read_text())]
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    success=[];failed=[]
    with chess.syzygy.open_tablebase(a.tables) as tb, subprocess.Popen(["node",str(ROOT/"tactical_cli.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1) as proc:
        for r in rows:
            try:
                n=rebuild(r,tb,proc);success.append(n)
                print("STAGED",r["id"],len(n["pv"]),flush=True)
            except ValueError as exc:
                failed.append({"id":r["id"],"reason":str(exc)})
                print("UNRESOLVED",failed[-1],flush=True)
        proc.stdin.close()
    (out/"positions.json").write_text(json.dumps(success,separators=(",",":"))+"\n")
    report={"policy":5,"expected":len(rows),"passed":len(success),"unresolved":failed}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report),flush=True)
    if failed:raise SystemExit(1)
if __name__=="__main__":main()
