"""Clock-aware Syzygy interpretation for the training draw convention.
Training automatically ends on the third occurrence or 100 halfmoves, with
mate taking precedence. This is not the full FIDE optional-claim protocol.
Raw WDL/DTZ are history-independent; repetition is evaluated on the actual
path. At the one-ply rounding boundary expand legal moves, not a rounded DTZ.
"""
import chess
from functools import lru_cache
def fen(b):return b.fen(en_passant="legal")
def key(b):return " ".join(fen(b).split()[:4])
def terminal(b):
    if b.is_checkmate():return "checkmate"
    if b.is_stalemate():return "stalemate"
    if b.is_insufficient_material():return "insufficient material"
    if b.is_repetition(3):return "threefold repetition"
    if b.halfmove_clock>=100:return "fifty-move claim"
    return None
class Oracle:
    def __init__(self,tb):
        self.tb=tb
        self.raw={}
        self.boundary={}
    def raw_probe(self,b):
        if b.is_checkmate():return -2,0
        if b.is_stalemate() or b.is_insufficient_material():return 0,0
        return self.tb.probe_wdl(b),self.tb.probe_dtz(b)
    def row(self,b):
        k=key(b)
        if k not in self.raw:
            result=[]
            for m in list(b.legal_moves):
                san=b.san(m);b.push(m)
                w,d=self.raw_probe(b);b.pop()
                result.append([m.uci(),san,w,d])
            self.raw[k]=result
        return self.raw[k]
    def value(self,b,w=None,d=None):
        end=terminal(b)
        if end:return -1 if end=="checkmate" else 0
        if w is None:w,d=self.raw_probe(b)
        if abs(w)!=2:return 0
        sign=1 if w>0 else -1
        if b.halfmove_clock==0:return sign
        total=b.halfmove_clock+abs(d)
        if total<100:return sign
        if total>100:return 0
        # DTZ may underestimate by one ply. At the boundary recurse only
        # through a finite clock interval; any capture/pawn move resets it.
        # Include reversible history in the memo key (different paths are not equal).
        k=(key(b),b.halfmove_clock,tuple(m.uci() for m in b.move_stack))
        if k in self.boundary:return self.boundary[k]
        scores=[]
        for u,s,cw,cd in self.row(b):
            b.push_uci(u);scores.append(-self.value(b,cw,cd));b.pop()
            if scores[-1]==1:break
        v=max(scores,default=0)
        self.boundary[k]=v
        return v
    def analyze(self,b):
        out=[]
        for u,s,w,d in self.row(b):
            m=chess.Move.from_uci(u);zero=b.is_zeroing(m);b.push(m)
            v=-self.value(b,w,d)
            # A losing opponent may force an immediate training draw by
            # reaching the third occurrence / clock threshold on its reply.
            if v==1 and b.halfmove_clock>=7 and not terminal(b):
                for reply in list(b.legal_moves):
                    b.push(reply);end=terminal(b);b.pop()
                    if end in ("threefold repetition","fifty-move claim"):
                        v=0;break
            distance=abs(d);repeated=b.is_repetition(2);b.pop()
            out.append((m,s,v,distance,zero,repeated))
        out.sort(key=lambda x:(-x[2],0 if x[2]>0 and x[4] else 1,
                    x[3] if x[2]>0 else -x[3] if x[2]<0 else 0,
                    x[5] if x[2]>0 else not x[5],x[0].uci()))
        return [x[:5] for x in out]
