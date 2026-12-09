from pathlib import Path
import csv, json, random, subprocess, tempfile, argparse
ROOT=Path(__file__).resolve().parents[1]
def decode(i):
 t=i%2;i//=2;b=i%64;i//=64;w=i%64;return w,b,i//64+8,t
def square(s):return 'abcdefgh'[s%8]+str(s//8+1)
def fen(w,b,p,t):
 board={w:'K',b:'k',p:'P'};rows=[]
 for r in range(7,-1,-1):
  line='';n=0
  for f in range(8):
   c=board.get(r*8+f)
   if c:
    if n:line+=str(n);n=0
    line+=c
   else:n+=1
  if n:line+=str(n)
  rows.append(line)
 return '/'.join(rows)+(' b' if t else ' w')+' - - 0 1'
def generate(tmp):
 states=(tmp/'bitbase.bin').read_bytes(); dist=(tmp/'distance.bin').read_bytes();groups={x:[] for x in ('king','pawn','defence','tempo')}
 for i,tag,tempo,d,ms in csv.reader((tmp/'candidates.tsv').open(),delimiter='\t'):
  i=int(i);w,b,p,t=decode(i);moves=[]
  for a in ms.strip(';').split(';'):
   f,to,pr,j=a.split(',');f,to,j=map(int,(f,to,j));win=j==-2 or (j>=0 and states[j]==2);moves.append(dict(f=f,to=to,promotion=pr if pr!='-' else '',win=win,plies=(1 if j==-2 else dist[j]+1) if win else None,san=('K' if f in (w,b) else '')+('x' if t and to==p else '')+square(to)))
  good=[m for m in moves if m['win']!=bool(t)][0]; rec=dict(id=f'KPK-{i}',w=w,b=b,p=p,t=t,fen=fen(w,b,p,t),theme=tag,tempo=bool(int(tempo)),moves=moves,solution=good['san'],plies=None if t else int(d))
  groups[tag].append(rec)
  if int(tempo):groups['tempo'].append(rec.copy())
 rng=random.Random(20261209);out=[];used=set()
 for theme,pool in groups.items():
  rng.shuffle(pool);pool.sort(key=lambda x: (x['tempo'] if theme!='tempo' else False))
  # round robin by pawn rank to create varied examples; avoid same board across groups.
  count=0
  for a in pool:
   board=(a['w'],a['b'],a['p']);
   if board in used:continue
   used.add(board);a['theme']=theme;out.append(a);count+=1
   if count==12:break
 assert len(out)==48
 for a in out:
  assert sum(m['win'] != bool(a['t']) for m in a['moves'])==1
  assert len(a['moves'])>=3
 (ROOT/'positions.json').write_text(json.dumps(out,indent=2)+'\n')
 pgn=[]
 names={'king':'King manoeuvre','pawn':'Pawn timing','defence':'Drawing defence','tempo':'Tempo sensitivity'}
 for a in out:
  g=next(m for m in a['moves'] if m['win']!=bool(a['t']));objective='Black to move and draw' if a['t'] else 'White to move and win'
  # No checking SAN suffix can occur in selected moves except a pawn advance checking black.
  def san(m):
   f,to=m['f'],m['to'];s=m['san'];
   if not a['t'] and f==a['p'] and a['b']//8==to//8+1 and abs(a['b']%8-to%8)==1:s+='+'
   return s
  for m in a['moves']:m['san']=san(m)
  move=('1... ' if a['t'] else '1. ')+g['san'];bad=' '.join('('+('1... ' if a['t'] else '1. ')+m['san']+' {'+('White wins' if m['win'] else 'Draw')+'})' for m in a['moves'] if m is not g)
  pgn.append(f'[Event "{a["id"]} | {names[a["theme"]]}"]\n[Site "ChessLab prototype"]\n[Date "????.??.??"]\n[Round "-"]\n[White "White"]\n[Black "Black"]\n[Result "*"]\n[SetUp "1"]\n[FEN "{a["fen"]}"]\n\n{{{objective}. Find the unique move preserving the outcome.}} {move} {{Correct. Exact KPK win/draw result, ignoring the fifty-move rule.}} {bad} *\n')
 (ROOT/'positions.json').write_text(json.dumps(out,indent=2)+'\n')
 (ROOT/'training.pgn').write_text('\n'.join(pgn))
 for n in range(2):(ROOT/f'training-{n+1}.pgn').write_text('\n'.join(pgn[n*24:(n+1)*24]))
 print('Generated',len(out),'exercises; 12 per category; one outcome-preserving move each.')
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as t:
  tmp=Path(t);exe=tmp/'kpk';subprocess.run(['g++','-std=c++17','-O3',str(ROOT/'src/kpk.cpp'),'-o',str(exe)],check=True);subprocess.run([str(exe),str(tmp)],check=True);generate(tmp)
 html=(ROOT/'src/template.html').read_text().replace('/*__POSITIONS__*/', (ROOT/'positions.json').read_text())
 (ROOT/'legacy.html').write_text(html)
