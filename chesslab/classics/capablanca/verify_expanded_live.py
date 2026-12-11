"""Verify the published Chapter III cache bytes, then run a real public branch session."""
import hashlib, json, os, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

D=Path(__file__).resolve().parent
BASE=os.environ.get("CHESSLAB_PUBLIC_BASE","https://sivaramambikasaran.com/chesslab/").rstrip("/")+"/classics/capablanca/"
paths=["chapter3-training-pack.json","middlegame-pilot.html","middlegame-pilot.mjs","middlegame-cache.mjs","middlegame-session.mjs","middlegame-policy.mjs","engine-assessment.mjs"]
paths += [str(x.relative_to(D)) for x in sorted((D/"cache3").glob("*.json"))]
assert len([p for p in paths if p.startswith("cache3/")])==9
deadline=time.monotonic()+600
while True:
    try:
        for name in paths:
            data=(D/name).read_bytes()
            sha=hashlib.sha256(data).hexdigest()
            req=urllib.request.Request(BASE+name+"?audit="+sha[:16],headers={"Cache-Control":"no-cache"})
            with urllib.request.urlopen(req,timeout=20) as res:
                assert res.read()==data,name
        break
    except Exception as exc:
        if time.monotonic()>=deadline: raise
        print("Public cache release not yet identical:",exc,flush=True)
        time.sleep(15)
print("CHAPTER3_EXPANDED_PUBLIC_IDENTITY_PASS",len(paths),flush=True)
cov=json.loads((D/"cache3/coverage.json").read_text())
root=next(x for x in cov["roots"] if any(b["id"]==x["id"] and b["mode"]=="strongest" for b in cov["branches"]))
branch=next(b for b in cov["branches"] if b["id"]==root["id"] and b["mode"]=="strongest")
second=next((x for x in branch["rows"] if x["uci"]!=branch["best"]),branch["rows"][0])
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    p=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    req=[];err=[]
    p.on("request",lambda r:req.append(r.url))
    p.on("pageerror",lambda e:err.append(str(e)))
    p.goto(BASE+"middlegame-pilot.html?example="+root["id"])
    p.wait_for_function("document.querySelector('#board').dataset.packReady==='ready'")
    p.locator("#limit").select_option("2");p.locator("#start").click()
    p.wait_for_function("document.querySelector('#board').dataset.packReady==='ready'")
    for i,u in enumerate([branch["first"],second["uci"]]):
        p.locator(f'#board [data-square="{u[:2]}"]').click()
        p.locator(f'#board [data-square="{u[2:4]}"]').click()
        p.wait_for_function("document.querySelector('#turn').textContent!=='Engine analysing'")
        assert "Decision not recorded" not in p.locator("#status").inner_text()
        assert p.locator("#board").get_attribute("data-last-cached")=="true"
        if i==0: assert p.locator("#board").get_attribute("data-fen")==branch["fen"]
    assert not any("stockfish" in r or ".wasm" in r for r in req),req
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not err,err
    browser.close()
print("CHAPTER3_EXPANDED_PUBLIC_BROWSER_PASS",flush=True)
