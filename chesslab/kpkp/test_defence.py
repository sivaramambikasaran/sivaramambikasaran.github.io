"""Policy-6 regression: never prefer a freely hanging promotion over a defended pawn on tied scores."""
import json, subprocess, sys
from pathlib import Path
import chess, chess.syzygy
from adjudication import Oracle, fen
from release_rebuild import ranked
ROOT=Path(__file__).resolve().parent
START="3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1"
LINE="e6e7 b4b3 e7e8q b3b2 e8e1 a3a2 e1a5 a2b1 d8d7 b1c2 a5a2 c2c1 a2c4 c1d2 c4b3".split()
with chess.syzygy.open_tablebase(sys.argv[1]) as tb, subprocess.Popen(["node",str(ROOT/"tactical_cli.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1) as proc:
    b=chess.Board(START)
    for u in LINE:b.push_uci(u)
    assert fen(b)=="8/3K4/8/8/8/1Q6/1p1k4/8 b - - 11 8"
    o=Oracle(tb)
    options=ranked(b,o,proc)
    by={x[0].uci():(x,meta) for x,meta in options}
    assert all(x[2]==-1 for x,_ in options),options
    assert options[0][0][0].uci()=="d2c1",options
    assert by["d2c1"][1][10]==by["b2b1q"][1][10]==-900
    assert by["d2c1"][1][11]==1
    assert all(by["b2b1"+piece][1][11]==0 for piece in "qrbn")
    print("DEFENDED_PAWN_SYZYGY_PASS",json.dumps({u:[x[2],meta[10],meta[11]] for u,(x,meta) in by.items()}),flush=True)
    b.push_san("Kc1")
    assert o.value(b)==1
    b.push_san("Qxb2+")
    assert o.value(b)==0
    b.push_san("Kxb2")
    assert b.is_insufficient_material()
    proc.stdin.close()
print("PASS: exact supplied history, all Black WDL losses, defended retention and legal drawing recapture")
