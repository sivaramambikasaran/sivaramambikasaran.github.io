# ChessLab — KPKP module

Original king-and-pawn versus king-and-pawn training. Always White to move. All correct outcome-preserving moves accepted. Full ending required; no first-move-only completion.

Generation: `python generate.py /path/to/syzygy` with python-chess and three/four-piece WDL+DTZ tables. The candidate labels are evidence-based geometry or first-move properties, not assertions of a named theoretical motif. Each selected record contains the reference variation, all legal moves and WDL outcomes along that line, and its terminal result. Difficulty is a heuristic based on line length.

The browser uses an independently authored restricted standard-chess rules engine (at most four pieces, no castling rights), including pawn double moves, captures, en passant, promotions, checks, mate and stalemate. The checked reference states are cached locally; non-reference branches use the Lichess tablebase API, with a local legality/SAN cross-check and explicit pause on errors. Only FEN is sent. Threefold/50-move claims are automatic for training; approximate DTZ rounding around the fifty-move boundary requires additional audit.

Classical SVG pieces are shared from v02; see ../v02/pieces/LICENSE.txt. New positions and explanations are original, not transcribed from books. Local progress is separate from KPK progress. Independent expert review and calibration remain pending.
