"""Production asset identity plus independent public learning and repertoire browser QA."""
import hashlib, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = os.environ.get("CHESSLAB_PUBLIC_BASE", "https://sivaramambikasaran.com/chesslab/").rstrip("/") + "/"
ASSETS = [
    "index.html", "catalogue.js", "classics/capablanca/course.css",
    "classics/capablanca/course.html", "classics/capablanca/learning-progress.mjs",
    "kpkp/app.js", "kpkp/index.html", "v02/app.js", "v02/index.html",
    "learning/arrow.mjs", "learning/book-evaluation.mjs", "learning/line-items.mjs",
    "learning/line.css", "learning/line.html", "learning/line.mjs",
    "learning/progress.js", "learning/puzzle.css", "learning/puzzle.js",
    "openings/course.html", "openings/course.mjs", "openings/courses.css",
    "appearance/training.js", "appearance/training.css",
]
def digest(data):
    return hashlib.sha256(data).hexdigest()
expected = {p: digest((ROOT / p).read_bytes()) for p in ASSETS}
deadline = time.monotonic() + 600
while True:
    mismatches = []
    for path, sha in expected.items():
        try:
            req = urllib.request.Request(BASE + path + "?audit=" + sha[:16],
                                         headers={"Cache-Control": "no-cache", "User-Agent": "ChessLab-release-audit"})
            with urllib.request.urlopen(req, timeout=20) as res:
                actual = digest(res.read())
            if actual != sha:
                mismatches.append((path, sha, actual))
        except Exception as exc:
            mismatches.append((path, str(exc)))
    if not mismatches:
        break
    if time.monotonic() >= deadline:
        raise AssertionError(f"Public asset identity failed: {mismatches}")
    print("Waiting for matching public assets:", mismatches, flush=True)
    time.sleep(15)
print(f"PUBLIC_ASSET_IDENTITY_PASS {len(expected)} assets at {BASE}", flush=True)

# Reuse the precise candidate browser fixtures, but force all page navigation
# to the public deployment. Refuse to run if the fixture no longer has its
# expected local-base expression; never silently fall back to localhost.
test = ROOT / "learning" / "test_browser.py"
source = test.read_text()
needle = 'base=f"http://127.0.0.1:{server.server_port}/"'
assert source.count(needle) == 1, "Update public adapter for changed fixture"
source = source.replace(needle, "base=" + repr(BASE))
exec(compile(source, str(test), "exec"), {"__file__": str(test), "__name__": "__main__"})
print("PUBLIC_TRAIN_LEARN_BROWSER_PASS", flush=True)
