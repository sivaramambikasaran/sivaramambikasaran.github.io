"""Independent rule-50 boundary audit with finite legal-move search."""
import sys
import chess,chess.syzygy
from adjudication import Oracle, terminal
def brute(b,tb):
    if b.is_checkmate():return -1
    if b.is_stalemate() or b.is_insufficient_material() or b.is_repetition(3) or b.halfmove_clock>=100:return 0
    if b.halfmove_clock==0:
        w=tb.probe_wdl(b);return w//2 if abs(w)==2 else 0
    values=[]
    for m in list(b.legal_moves):
        b.push(m);values.append(-brute(b,tb));b.pop()
        if values[-1]==1:break
    return max(values)
with chess.syzygy.open_tablebase(sys.argv[1]) as tb:
    o=Oracle(tb);n=0
    for f in ["7k/5Q2/6K1/8/8/8/8/8 w - - 0 1","7k/8/6K1/5Q2/8/8/8/8 b - - 0 1","8/8/8/8/3k4/5K2/4P3/8 w - - 0 1","8/8/8/8/3k4/5K2/4P3/8 b - - 0 1","3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1","8/8/2P5/8/5p2/K4k2/8/8 w - - 0 1"]:
        b=chess.Board(f)
        if not b.is_valid():continue
        for h in (97,98,99,100):
            b.halfmove_clock=h
            assert o.value(b)==brute(b,tb),(b.fen(),o.value(b),brute(b,tb))
            n+=1
    b=chess.Board("7k/8/8/8/8/8/8/KQ6 w - - 99 1")
    # Mate takes precedence over clock: test explicitly with a mate-in-one.
    b=chess.Board("7k/8/5KQ1/8/8/8/8/8 w - - 99 1")
    mate=next(m for m in b.legal_moves if (lambda c:c.is_checkmate())(b.copy(stack=False)) ) if False else None
    for m in list(b.legal_moves):
        b.push(m)
        if b.is_checkmate():assert terminal(b)=="checkmate" and o.value(b)==-1;mate=m
        b.pop()
    assert mate is not None
    b=chess.Board("7k/8/8/8/8/8/8/KQ6 w - - 0 1")
    # Same placement/turn, different history. Third occurrence is a draw.
    for u in ["a1a2","h8h7","a2a1","h7h8"]*2:b.push_uci(u)
    assert terminal(b)=="threefold repetition"
    fresh=chess.Board(b.fen());assert terminal(fresh) is None
    assert o.value(b)==0 and o.value(fresh)==1
    print("DRAW_RULE_TEST_PASS",n,"clock-boundary comparisons; mate precedence and history-sensitive repetition")
