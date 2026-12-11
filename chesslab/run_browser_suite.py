"""Run existing acceptance assertions with an independently selected browser.
WebKit is Safari's engine, not the Safari browser. Chrome uses the branded channel.
Firefox has no Playwright mobile-emulation flag; use the same small viewport."""
import argparse,contextlib,os,runpy,sys
from pathlib import Path
import playwright.sync_api as api
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("browser",choices=["chrome","firefox","webkit"])
p.add_argument("--public",action="store_true")
args=p.parse_args()
real=api.sync_playwright
class Launcher:
 def __init__(self,pw):self.pw=pw
 def launch(self,*a,**kw):
  if args.browser=="chrome":return self.pw.chromium.launch(*a,channel="chrome",**kw)
  return getattr(self.pw,args.browser).launch(*a,**kw)
class Proxy:
 def __init__(self,pw):self.chromium=Launcher(pw)
@contextlib.contextmanager
def selected():
 with real() as pw:yield Proxy(pw)
api.sync_playwright=selected
original=api.Browser.new_page
def page(self,*a,**kw):
 if args.browser=="firefox":kw.pop("is_mobile",None)
 return original(self,*a,**kw)
api.Browser.new_page=page
public="https://sivaramambikasaran.com/chesslab/"
scripts=["learning/test_browser.py","learning/test_flashcards.py","openings/test_flexible_repertoire.py","openings/test_courses.py","test_preserve_progress.py"]
if args.public:
 os.environ["CHESSLAB_PUBLIC_BASE"]=public
 os.environ["CHESSLAB_FLASHCARD_PUBLIC"]=public
 os.environ["CHESSLAB_FLEXIBLE_PUBLIC"]=public
 scripts[0]="verify_learning_live.py"
for name in scripts:
 sys.argv=[str(ROOT/name)]
 if args.public and name=="openings/test_courses.py":sys.argv.append(public+"openings/")
 print("BROWSER_SUITE_BEGIN",args.browser,name,flush=True)
 runpy.run_path(str(ROOT/name),run_name="__main__")
 print("BROWSER_SUITE_PASS",args.browser,name,flush=True)
