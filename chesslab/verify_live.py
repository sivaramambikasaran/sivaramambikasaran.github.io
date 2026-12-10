"""Compare publicly served ChessLab assets to this checkout, including the policy-5 corpus."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen
ROOT = Path(__file__).resolve().parent
BASE = "https://sivaramambikasaran.com/chesslab/"
def digest(data):
    return hashlib.sha256(data).hexdigest()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempts", type=int, default=1)
    parser.add_argument("--interval", type=int, default=15)
    args = parser.parse_args()
    manifest = json.loads((ROOT / "kpkp/manifest.json").read_text())
    assert manifest["replyPolicy"] == manifest["runtimeReplyPolicy"] and manifest["replyPolicy"] >= 5
    paths = ["index.html", "catalogue.js", "catalogue.css", "course-index.json",
             "v02/index.html", "v02/app.js", "v02/core.js", "v02/style.css",
             "v02/positions.js", "v02/positions.json", "v02/table-P.js",
             "v02/table-Q.js", "v02/table-R.js", "v02/training.pgn",
             "kpkp/index.html", "kpkp/app.js", "kpkp/rules.js", "kpkp/challenge.js",
             "kpkp/tactical.js", "kpkp/adjudication.js", "kpkp/style.css",
             "kpkp/manifest.json", "kpkp/training.pgn"]
    paths += ["kpkp/"+p for p in manifest["files"] + list(manifest["cacheFiles"].values())]
    paths += ["v02/pieces/"+color+piece+".svg" for color in "wb" for piece in "KQRBNP"]
    # Actual directory routes must serve the corresponding index, not an old redirect.
    routes = [("", "index.html"), ("v02/", "v02/index.html"), ("kpkp/", "kpkp/index.html")]
    routes += [(p,p) for p in paths if p not in {"index.html","v02/index.html","kpkp/index.html"}]
    for attempt in range(1, args.attempts+1):
        failures = []
        for route, path in routes:
            expected = (ROOT / path).read_bytes()
            # The cache-buster avoids stale CDN objects without mutating the site.
            url = BASE + route + "?verify=" + digest(expected)[:16]
            try:
                with urlopen(Request(url, headers={"User-Agent":"ChessLab-deployment-verifier/1.0","Cache-Control":"no-cache"}), timeout=25) as response:
                    data=response.read()
                    if response.status != 200 or data != expected:
                        failures.append(f"{route or '/'} expected {digest(expected)} got {digest(data)} (HTTP {response.status})")
                    else:
                        print(f"PASS {route or '/'} {digest(data)}", flush=True)
            except Exception as exc:
                failures.append(f"{route or '/'}: {exc}")
        if not failures:
            print(f"LIVE_DEPLOYMENT_PASS {len(routes)} exact file matches; policy {manifest['replyPolicy']}, {manifest['count']} KPKP roots", flush=True)
            return
        print(f"Attempt {attempt}/{args.attempts}: {len(failures)} mismatches/errors", flush=True)
        print("\n".join(failures), flush=True)
        if attempt < args.attempts:
            time.sleep(args.interval)
    raise SystemExit("LIVE_DEPLOYMENT_NOT_VERIFIED")
if __name__ == "__main__":
    main()
