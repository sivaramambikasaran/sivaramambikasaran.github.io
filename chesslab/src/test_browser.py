"""Optional smoke/integration tests: Python Playwright + Chromium."""
from pathlib import Path
import json, os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
ps=json.loads((root/'positions.json').read_text())
def sq(i):return 'abcdefgh'[i%8]+str(i//8+1)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1200,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 html=(root/'index.html').read_text();page.set_content(html);assert page.locator('.sq').count()==64
 page.screenshot(path='/tmp/chesslab-preview.png',full_page=True)
 for n,a in enumerate(ps):
  good=next(m for m in a['moves'] if m['win']!=bool(a['t']))
  bad=next(m for m in a['moves'] if m['win']==bool(a['t']))
  assert page.locator('#fen').inner_text()==a['fen']
  for m in (bad,good):
   page.locator(f'button[aria-label^="{sq(m["f"])}"]').evaluate("el=>el.click()");page.locator(f'button[aria-label^="{sq(m["to"])}"]').evaluate("el=>el.click()")
   assert ('Try again' if m is bad else 'Correct!') in page.locator('#feedback').inner_text()
  assert page.locator('#moves .move').count()==len(a['moves'])
  page.locator('#next').evaluate("el=>el.click()")
 assert page.locator('#progressText').inner_text()=='48/48'
 assert page.locator('#accuracy').inner_text()=='0%'
 # Storage persistence requires a normal file/HTTP origin; not tested in this sandbox.
 page.on('dialog',lambda d:d.accept());page.locator('#cycle').evaluate("el=>el.click()");assert page.locator('#progressText').inner_text()=='0/48'
 page.locator('#filter').select_option('tempo');assert page.locator('#progressText').inner_text()=='0/12'
 page.locator('#flip').evaluate("el=>el.click()");assert page.locator('.sq').first.get_attribute('aria-label').startswith('h1')
 page.locator('#hint').evaluate("el=>el.click()");page.locator('#reveal').evaluate("el=>el.click()");assert 'Solution:' in page.locator('#feedback').inner_text()
 assert not errors,errors
 browser.close()
print('PASS: 48 exercises, incorrect/correct feedback, outcome listing, cycle reset, filter, flip, hint, solution; no browser exceptions.')
