import json
from pathlib import Path
import chess, chess.pgn
D=Path(__file__).parent
d=json.loads((D/"chapter3.json").read_text())
assert [r["example"] for r in d["records"]]==list(range(43,50))
assert {r["section"] for r in d["records"]}=={17,18,19}
count=plies=0
for r in d["records"]:
 root=chess.Board(r["fen"])
 assert root.is_valid(), (r["example"],root.status())
 for line in [r["line"],*r["variations"]]:
  b=root.copy();game=chess.pgn.Game();game.setup(b);node=game
  for san in line:
   try:
    move=b.parse_san(san)
    assert b.san(move)==san,(san,b.san(move))
   except Exception as e:
    raise AssertionError((r["example"],line,san,b.fen())) from e
   node=node.add_variation(move);b.push(move);plies+=1
  assert list(game.mainline_moves())==list(b.move_stack)
  count+=1
  if r["example"]==43 and line==r["line"]:assert b.is_checkmate()
print(f"CHAPTER3_HISTORICAL_LEGALITY_PASS {len(d['records'])} roots {count} lines {plies} plies")

with (D/"chapter3-historical.pgn").open() as stream:
 for r in d["records"]:
  for line in [r["line"],*r["variations"]]:
   game=chess.pgn.read_game(stream);assert game and not game.errors
   assert game.board().fen()==chess.Board(r["fen"]).fen()
   b=game.board();san=[]
   for m in game.mainline_moves():san.append(b.san(m));b.push(m)
   assert san==line
 assert chess.pgn.read_game(stream) is None
print("CHAPTER3_PGN_ROUNDTRIP_PASS",flush=True)
