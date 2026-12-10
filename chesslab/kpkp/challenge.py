"""Rebuild KPKP reference lines from the same roots with stronger Black replies.
Ranking is WDL first, DTZ second in decisive positions, then practical pressure:
avoid conceding a terminal draw, minimise White's correct-reply fraction/count,
avoid repeated positions, prefer checks, deterministic tie-break only at the end.
"""
import argparse, collections, json
from fractions import Fraction
from pathlib import Path
import chess, chess.syzygy
from generate import analyze, fen, terminal, value
ROOT=Path(__file__).resolve().parent
def pressure(b,tb,choice):
    m,san,v,d,zero=choice
    b.push(m)
    end=terminal(b)
    replies=[] if end else analyze(b,tb)
    best=max((x[2] for x in replies),default=0)
    good=sum(x[2]==best for x in replies)
    # If the move zeroes the clock or mates, the next zeroing event is now.
    distance=1 if zero or end else 1+d
    # Repetition count for the successor (including this occurrence).
    repeats=2 if b.is_repetition(2) else 1
    rank=(-v, -distance if v<0 else distance if v>0 else 0,
          int(bool(end)), Fraction(good,len(replies)) if replies else Fraction(1),
          good,repeats,-int(b.is_check()),m.uci())
    meta=[distance,int(bool(end)),good,len(replies),repeats,int(b.is_check())]
    b.pop()
    return rank,meta
def ranked(b,tb,choices):
    if b.turn:return [(x,None) for x in choices]
    ranked_choices=[]
    for x in choices:
        rank,meta=pressure(b,tb,x)
        ranked_choices.append((rank,x,meta))
    ranked_choices.sort(key=lambda x:x[0])
    return [(x,meta) for _,x,meta in ranked_choices]
def rebuild(r,tb):
    b=chess.Board(r["fen"]);v=r["objective"];states=[];pv=[]
    for i in range(500):
        end=terminal(b)
        if end:break
        choices=ranked(b,tb,analyze(b,tb))
        m,san,z,d,zero=choices[0][0]
        if z!=(v if b.turn else -v):raise ValueError((r["id"],fen(b),z))
        states.append([fen(b),m.uci(),[[a.uci(),s,z,meta] for (a,s,z,_,_),meta in choices]])
        pv.append(m.uci());b.push(m)
    else:raise ValueError(("line too long",r["id"]))
    assert b.is_checkmate() if v else not b.is_checkmate(),r["id"]
    # Preserve exercise IDs, roots, themes and previous difficulty classification.
    return dict(r,pv=pv,states=states,end=end)
def main():
    a=argparse.ArgumentParser();a.add_argument("tables");a.add_argument("--emit",action="store_true");a=a.parse_args()
    manifest=json.loads((ROOT/"manifest.json").read_text())
    rows=[r for f in manifest["files"] for r in json.loads((ROOT/f).read_text())]
    changed=0;out=[]
    with chess.syzygy.open_tablebase(a.tables) as tb:
        for r in rows:
            n=rebuild(r,tb);changed+=n["pv"]!=r["pv"];out.append(n)
            if a.emit:print("CHALLENGE_RECORD "+json.dumps(n,separators=(",",":")),flush=True)
    print("CHALLENGE_SUMMARY",json.dumps(dict(positions=len(out),changed=changed,plies=sum(len(r["pv"]) for r in out),blackReplies=sum(len(r["pv"])//2 for r in out))),flush=True)
if __name__=="__main__":main()
