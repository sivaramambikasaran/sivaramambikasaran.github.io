import chess,chess.pgn,json,io,sys
from pathlib import Path
D=Path(__file__).parent;d=json.loads((D/"chapter2.json").read_text());errors=[];pgn=[];plies=0;count=0
assert [s["number"] for s in d["sections"]]==list(range(9,17))
assert set(x["example"] for x in d["records"])==set(range(22,43))
for r in d["records"]:
 if r["fen"] is None:
  assert r["example"]==32 and r["diagramOnly"]=={"a5":"wN","d5":"bB"};continue
 for line in [r["line"]]+[r["line"][:a["at"]]+a["line"] for a in r["alternatives"]]:
  b=chess.Board(r["fen"])
  try:
   assert b.is_valid(),b.status()
   if line==r["line"]:
    q=b.copy();check={x["at"]:x["fen"] for x in r.get("checkpoints",[])}
    for i,s in enumerate(line,1):
     q.push_san(s)
     if i in check:assert q.epd()==check[i],(r["id"],i,q.epd(),check[i])
   g=chess.pgn.Game();g.setup(b);g.headers.update({"Event":"Capablanca 1921 Chapter II "+r["id"],"Result":"*"});n=g
   for san in line:
    m=b.parse_san(san);assert b.san(m)==san,(san,b.san(m));n=n.add_variation(m);b.push(m);plies+=1
   assert not chess.pgn.read_game(io.StringIO(str(g))).errors
   pgn.append(str(g));count+=1
  except Exception as e:errors.append((r["id"],str(e),b.fen()));print("CHAPTER2_ERROR",errors[-1],flush=True)
assert not errors,errors
(D/"chapter2-historical.pgn").write_text("\n\n".join(pgn)+"\n")
print("CHAPTER2_SOURCE_PASS",len(d["records"]),count,plies)
