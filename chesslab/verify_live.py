"""Compare publicly served ChessLab assets to this checkout, for each independent course."""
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
    parser.add_argument("--course", choices=["all","catalogue","kpk","kpkp"], default="all")
    args = parser.parse_args()
    paths=[];routes=[]
    if args.course in ("all","catalogue"):
        paths += ["catalogue.js","catalogue.css","course-index.json","v02/pieces/bN.svg"]
        routes.append(("","index.html"))
    if args.course in ("all","kpk"):
        routes.append(("v02/","v02/index.html"))
        paths += ["v02/"+p for p in ("app.js","core.js","style.css","positions.js","positions.json",
                    "table-P.js","table-Q.js","table-R.js","training.pgn","lessons.html")]
        paths += [f"v02/training-{n}.pgn" for n in range(1,10)]
        if (ROOT/"v02/release-identity.json").exists():paths.append("v02/release-identity.json")
    if args.course in ("all","kpkp"):
        manifest=json.loads((ROOT/"kpkp/manifest.json").read_text())
        assert manifest["replyPolicy"] == manifest["runtimeReplyPolicy"] and manifest["replyPolicy"] >= 5
        routes.append(("kpkp/","kpkp/index.html"))
        paths += ["kpkp/"+p for p in ("app.js","rules.js","challenge.js","tactical.js","adjudication.js","precision.js",
                    "style.css","manifest.json","training.pgn","release-report.json")]
        paths += [f"kpkp/training-{n}.pgn" for n in range(1,12)]
        paths += ["kpkp/"+p for p in manifest["files"]+list(manifest["cacheFiles"].values())]
        paths.append("v02/style.css")
        if (ROOT/"kpkp/release-identity.json").exists():paths.append("kpkp/release-identity.json")
    if args.course in ("all","kpk","kpkp"):
        paths += ["difficulty.js","completion.js","examination.js"]
        paths += ["v02/pieces/"+color+piece+".svg" for color in "wb" for piece in "KQRBNP"]
    routes += [(p,p) for p in sorted(set(paths))]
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
            print(f"LIVE_DEPLOYMENT_PASS {args.course} {len(routes)} exact file matches", flush=True)
            return
        print(f"Attempt {attempt}/{args.attempts}: {len(failures)} mismatches/errors", flush=True)
        print("\n".join(failures), flush=True)
        if attempt < args.attempts:
            time.sleep(args.interval)
    raise SystemExit("LIVE_DEPLOYMENT_NOT_VERIFIED")
if __name__ == "__main__":
    main()
