"""Check all full reference trajectories against independently calculated objective evidence."""
import json
from pathlib import Path
import chess
D=Path(__file__).parent
rows={r["id"]:r for r in json.loads((D/"chapter3.json").read_text())["records"]}
traces=json.loads((D/"chapter3-training-traces.json").read_text())
pack=json.loads((D/"chapter3-training-pack.json").read_text())
facts={tuple(x[:3]):x[3] for x in pack["facts"]}
weights={chess.PAWN:1,chess.KNIGHT:3,chess.BISHOP:3,chess.ROOK:5,chess.QUEEN:9,chess.KING:0}
counts={}
for t in traces:
 r=rows[t["id"]];side=t["side"]=="w";root=chess.Board(t["root"])
 def material(b):return sum(w*(len(b.pieces(k,side))-len(b.pieces(k,not side))) for k,w in weights.items())
 b=root.copy();accepted=0;goal=False;maintained=None
 for i,a in enumerate(t["records"],1):
  assert a["root"]==b.fen()
  accepted+=a["grade"]["accepted"]
  b.push_uci(a["uci"])
  if a["reply"]:b.push_uci(a["reply"])
  assert b.fen()==a["after"]
  terminal=b.is_game_over(claim_draw=True)
  win=b.is_checkmate() and b.turn!=side
  endpoint=facts.get((b.fen(),t["depth"],"")) if not terminal else None
  initial=t["records"][0]["grade"]["best"]
  mate=bool(endpoint and endpoint["kind"]=="mate" and endpoint["value"]>0)
  cp=endpoint["value"] if endpoint and endpoint["kind"]=="cp" else None
  maintained=bool(mate or (initial["kind"]=="cp" and cp is not None and cp>=initial["value"]-50)) if endpoint else None
  if terminal:goal=win
  else:
   eligible=i>=2 and accepted==i and endpoint is not None
   goal=bool(eligible and ((r["goal"]=="material" and material(b)-material(root)>=r["materialGain"] and (mate or (cp is not None and cp>=100))) or (r["goal"]=="pressure" and (mate or (cp is not None and cp>=100 and maintained)))))
  if i<len(t["records"]):assert not goal and not terminal,(r["id"],i)
 assert t["checkpoint"]["achieved"]==goal,(r["id"],t["depth"],t["opposition"])
 assert t["checkpoint"]["gain"]==material(b)-material(root)
 if t["checkpoint"]["evidence"]["endpoint"] is not None:assert t["checkpoint"]["evidence"]["maintained"]==maintained
 if t["ended"]=="horizon":assert t["completed"]==r["horizon"] and not goal
 k=(r["example"],t["depth"]);counts.setdefault(k,[0,0]);counts[k][0]+=goal;counts[k][1]+=bool(accepted==t["completed"] and (goal or maintained))
assert len(counts)==14
for k,v in sorted(counts.items()):print("OBJECTIVE_EVIDENCE",k,"goal",v[0],"/2","precision",v[1],"/2",flush=True)
print("CHAPTER3_OBJECTIVE_AUDIT_PASS 7 positions, 28 full trajectories; no premature completion",flush=True)
