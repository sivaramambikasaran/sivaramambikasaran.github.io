"""Native Safari acceptance via Apple safaridriver, not Playwright WebKit."""
import functools,http.server,threading,os,json
from pathlib import Path
from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException,NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait,Select
from selenium.webdriver.support import expected_conditions as EC
ROOT=Path(__file__).resolve().parent
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=os.environ.get("CHESSLAB_PUBLIC_BASE",f"http://127.0.0.1:{server.server_port}/").rstrip("/")+"/"
 d=webdriver.Safari()
 try:
  assert d.capabilities.get("browserName","").lower()=="safari",d.capabilities
  print("NATIVE_SAFARI_VERSION",d.capabilities.get("browserVersion"),flush=True)
  d.set_window_size(1000,850)
  w=WebDriverWait(d,30,ignored_exceptions=(StaleElementReferenceException,NoSuchElementException))
  def js(s,*a):return d.execute_script(s,*a)
  def wait(s):return w.until(lambda _:js("return "+s))
  def go(s):d.get(base+s)
  def click(s):w.until(EC.element_to_be_clickable((By.CSS_SELECTOR,s))).click()
  def text(s):return w.until(EC.presence_of_element_located((By.CSS_SELECTOR,s))).text
  def move(u):
   click('#board [data-square="'+u[:2]+'"]');click('#board [data-square="'+u[2:4]+'"]')
  def count(s):return js("return document.querySelectorAll(arguments[0]).length",s)
  go("openings/course.html?course=white")
  seed={"schema":1,"courses":[{"id":"white","name":"Safari QA","color":"white","chapters":[{"id":"ch","name":"Main","sections":[{"id":"sec","name":"General","variations":[{"id":"v","name":"Two decisions","path":["e2e4","e7e5","g1f3","b8c6"]}]}]}]}]}
  js("localStorage.clear();localStorage.setItem('chesslab-repertoire-courses-v1',arguments[0]);localStorage.setItem('chesslab-auto-next-v1','no')",json.dumps(seed))
  go("openings/course.html?course=white")
  wait("document.querySelectorAll('#learning-actions a').length===3")
  assert js("return [...document.querySelectorAll('#learning-actions a')].map(x=>x.textContent)")==["Learn","Train","Flashcards"]
  for phase,expected in [("learn","Line learned."),("train","Line trained."),("relearn","Line relearned."),("retrain","Line retrained.")]:
   go("learning/line.html?course=white&phase="+phase)
   wait("document.querySelector('#status')?.textContent==='Your move — White.'")
   assert count(".learning-arrow")==int(phase in ("learn","relearn"))
   move("e2e4")
   wait("document.querySelector('#board')?.dataset.fen?.split(' ')[0]==='rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR'")
   wait("document.querySelector('#board [data-square=g1]')?.disabled===false")
   move("g1f3")
   wait("document.querySelector('#status')?.textContent==="+json.dumps(expected))
   print("NATIVE_SAFARI_PHASE_PASS",phase,flush=True)
  go("learning/line.html?course=white&phase=retrain")
  wait("document.querySelector('#status')?.textContent==='Your move — White.'")
  click("#hint");assert count(".hint-source")==1 and count(".learning-arrow")==0
  click("#hint");assert count(".learning-arrow")==1
  move("e2e4");wait("document.querySelector('#board [data-square=g1]')?.disabled===false")
  assert count(".learning-arrow")==0 and count(".hint-source")==0
  move("g1f3");wait("document.querySelector('#status')?.textContent.includes('Repeat without hints')")
  old=js("return localStorage.getItem('chesslab-learning-v1')")
  go("learning/flashcards.html?course=white")
  for i in range(2):
   wait("document.querySelectorAll('#board button').length===64")
   fen=js("return document.querySelector('#board').dataset.fen")
   move("e2e4" if fen.startswith("rnbqkbnr/pppppppp/") else "g1f3")
   wait("document.querySelector('#status')?.textContent.startsWith('Correct')")
   if i==0:click(".cl-next-item")
  assert js("return localStorage.getItem('chesslab-learning-v1')")==old
  go("openings/drill.html?course=white&variation=v&mode=exam")
  wait("document.querySelector('#drill-name')?.textContent.includes('Two decisions')")
  click("#drill-start")
  for u in ("e2e4","g1f3"):
   wait("document.querySelector('#drill-status')?.textContent==='Your move.'");move(u)
  wait("document.querySelector('#drill-turn')?.textContent==='Drill complete'")
  go("openings/course.html?course=white&manage=1")
  # Reacquire a stale handle during initial render; never repeat a successful destructive action.
  wait("document.querySelector('#delete-course') && !document.querySelector('#management').hidden && document.querySelector('[data-section=sec]')")
  def click_delete_section(driver):
   target=driver.find_element(By.XPATH,"//section[@data-section='sec']//button[normalize-space()='Delete section']")
   if not target.is_displayed() or not target.is_enabled():return False
   target.click();return True
  w.until(click_delete_section)
  w.until(EC.alert_is_present()).accept()
  wait("!document.querySelector('[data-section=sec]')")
  go("openings/course.html?course=white")
  wait("document.querySelector('#learning-progress')?.textContent.includes('1 trained')")
  assert js("return localStorage.getItem('chesslab-learning-v1')")==old
  assert count('[data-variation=v]')==1
  # Exercise a verified exact puzzle hint in both trainers.
  for route in ("v02/","kpkp/"):
   go(route+"?phase=train")
   wait("document.querySelector('#hint')?.disabled===false && document.querySelectorAll('#board button').length===64")
   click("#hint");assert count(".hint-source")==1 and count(".learning-arrow")==0
   click("#hint");assert count(".learning-arrow")==1
  print("NATIVE_SAFARI_ACCEPTANCE_PASS",flush=True)
 finally:d.quit()
