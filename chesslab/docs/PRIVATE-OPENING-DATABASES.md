# Private opening database setup

Use only lawfully acquired standard-start PGNs and the provider's applicable licence. Do not commit restricted raw files or derived indexes to a public repository. Classic Chess live browser access is currently blocked; private index overrides its live adapter. Lumbra's Gigabase requires acceptance of the provider's download terms. PGN Mentor redistribution rights have not been established. No actual new third-party corpus was acquired during this release.

From the repository root, on your own computer, install the dependency and build each index separately (extract compressed PGNs first):

```bash
python -m pip install python-chess==1.999
python chesslab/research/build_opening_database_index.py --source classic --attribution "Classic Chess; applicable licence" --output classic.json /path/to/classic.pgn
python chesslab/research/build_opening_database_index.py --source lumbra --attribution "Lumbra's Gigabase; applicable licence" --output lumbra.json /path/to/lumbra.pgn
python chesslab/research/build_opening_database_index.py --source pgnmentor --attribution "PGN Mentor; applicable licence" --output pgnmentor.json /path/to/mentor.pgn
```

Replace the placeholder attribution and file paths. The default filters the exact Three Knights root at ply 5 and indexes through 30 plies; the input game must reach the root. `--all-openings` is optional and can generate an oversized index; current limits are 100,000 entries and 25 MB. Select a smaller lawful corpus if needed. In Opening Studio > Game databases > Install a local database index, select the generated JSON and enable its source. This differs from importing a repertoire PGN, which adds branches to your chosen repertoire colour, not database statistics. The private index remains in browser storage on your device; no source PGN upload is necessary. For actual Lichess online statistics, generate your own API token at https://lichess.org/account/oauth/token, enter it directly in Sources and privacy, and enable the online source. Token stays in memory; never share it in chat or GitHub. Real authenticated access remains unverified until tested with your token.

For responsive local replies, install the verified expanded pack and Elite index and enable those local sources. Live queries and new engine calculations can take longer. The holdout results measure position-visit coverage, not exhaustive repertoire coverage.
