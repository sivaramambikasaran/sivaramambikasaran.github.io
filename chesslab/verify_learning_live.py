"""Production asset identity plus independent public learning and repertoire browser QA."""
import hashlib, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = os.environ.get("CHESSLAB_PUBLIC_BASE", "https://sivaramambikasaran.com/chesslab/").rstrip("/") + "/"
ASSETS = [
    "index.html", "catalogue.js", "classics/capablanca/course.css",
    "classics/capablanca/course.html", "classics/capablanca/learning-progress.mjs",
    "classics/capablanca/chapter1.json", "classics/capablanca/chapter2.json",
    "classics/capablanca/chapter3.json",
    "kpkp/app.js", "kpkp/index.html", "v02/app.js", "v02/index.html",
    "learning/arrow.mjs", "learning/book-evaluation.mjs", "learning/line-items.mjs",
    "learning/engine-resources.mjs", "classics/capablanca/engine-assessment.mjs", "openings/analysis-cache.mjs",
    "learning/line.css", "learning/line.html", "learning/line.mjs",
    "learning/progress.js", "learning/puzzle.css", "learning/puzzle.js", "learning/puzzle-hint.js",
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


# Exercise a real authored line to completion in every mode on a mobile
# viewport. No progress seeding; phase transitions come from actual moves.
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE+"classics/capablanca/course.html")
    page.wait_for_function(r"""()=>[1,2,3].every(n=>{const t=document.querySelector('#learning-'+n)?.textContent||'';return /^\d+ learned · \d+ not learned · \d+ trained · \d+ not trained$/.test(t)})""",timeout=30000)
    page.wait_for_load_state("networkidle",timeout=30000)
    assert not errors,errors
    item = page.evaluate("""async()=>{const {bookItems}=await import('../../learning/line-items.mjs');
      const {Chess}=await import('../../openings/vendor/chess.mjs');
      for(const item of await bookItems(1)){
        if(item.side!=='w'||item.path.some(u=>u.length!==4))continue;
        const game=new Chess(item.fen),moves=[];
        for(const u of item.path){if(game.turn()===item.side)moves.push({u,fen:game.fen()});
          game.move({from:u.slice(0,2),to:u.slice(2,4)});}
        if(moves.length>=2)return {...item,moves};
      }
      throw Error('No multi-decision White authored fixture');
    }""")
    labels={"learn":"Line learned.","train":"Line trained.","relearn":"Line relearned.","retrain":"Line retrained."}
    for phase in ("learn","train","relearn","retrain"):
        guided=phase in ("learn","relearn")
        page.goto(BASE+"learning/line.html?"+urlencode({"chapter":1,"variation":item["id"],"phase":phase}))
        for decision in item["moves"]:
            u,fen=decision["u"],decision["fen"]
            page.wait_for_function("""fen=>document.querySelector('#board')?.dataset.fen===fen &&
                document.querySelector('#board button')?.disabled===false""",arg=fen)
            assert page.locator("#board button").first.get_attribute("data-square")=="a8"
            assert page.locator("#board").get_attribute("data-orientation")=="white"
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            arrow=page.locator(".learning-arrow")
            if guided:
                assert arrow.get_attribute("data-from")==u[:2] and arrow.get_attribute("data-to")==u[2:4]
                assert arrow.is_visible() and arrow.evaluate("(e)=>getComputedStyle(e).pointerEvents")=="none"
            else:
                assert arrow.count()==0
            page.locator(f'#board [data-square="{u[:2]}"]').click()
            page.locator(f'#board [data-square="{u[2:4]}"]').click()
        page.wait_for_function("s=>document.querySelector('#status')?.textContent===s",arg=labels[phase])
        assert page.locator(".learning-arrow").count()==0
        state=page.evaluate("(item)=>ChessLabLearning.state('capablanca:1',item.id,item.revision)",item)
        assert state=={"learned":True,"trained":phase!="learn"},(phase,state)
        print("PUBLIC_AUTHORED_MOBILE_PHASE_PASS",phase,item["id"],len(item["moves"]),flush=True)
    page.reload()
    assert page.evaluate("(item)=>ChessLabLearning.state('capablanca:1',item.id,item.revision)",item)=={"learned":True,"trained":True}
    assert not errors,errors
    browser.close()
