"""Policy 7 bounded two-White-decision minimax, with exact admissible moves.
Scores measure scarcity, not human rating. A common budget is all-or-nothing.
"""
import chess
from adjudication import terminal
LIMIT=64
DEPTH=2
class BudgetExceeded(Exception):pass
def demand(total,good):
    return 0 if total<=1 else 100*(total-good)//total+(100 if good==1 else 0)
def evaluate(b,o,candidates,limit=LIMIT):
    """Return {UCI: pressure} or None if the shared node budget is exhausted.
    Candidates must already share the strongest policy-6 safety/progress tier.
    At future Black nodes maximise over WDL-preserving moves; at White nodes
    minimise over ALL outcome-preserving choices. No bonus for repetition or
    pawnless mating. This is bounded hypothetical resistance, not a full proof.
    """
    remaining=limit
    def visit(depth):
        nonlocal remaining
        if depth==0 or terminal(b) or not (b.pawns) or b.is_repetition(2):return 0
        if remaining<=0:raise BudgetExceeded()
        remaining-=1
        opts=o.analyze(b)
        if not opts:raise ValueError("Missing precision options")
        best=max(x[2] for x in opts)
        eligible=sorted((x for x in opts if x[2]==best),key=lambda x:x[0].uci())
        # The second White decision is the horizon; no unnecessary child probes.
        if b.turn and depth==1:return demand(len(opts),len(eligible))
        values=[]
        for x in eligible:
            white=b.turn
            b.push(x[0])
            try:values.append(visit(depth-int(white)))
            finally:b.pop()
        return (demand(len(opts),len(eligible))+min(values)) if b.turn else max(values)
    out={}
    try:
        for x in sorted(candidates,key=lambda x:x[0].uci()):
            b.push(x[0])
            try:out[x[0].uci()]=visit(DEPTH)
            finally:b.pop()
    except BudgetExceeded:return None
    return out
