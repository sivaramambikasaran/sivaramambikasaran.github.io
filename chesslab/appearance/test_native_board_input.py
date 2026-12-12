"""Actual macOS Safari drag/drop, cancellation, click and promotion smoke.
The isolated test course is not a published lesson or a user's browser profile.
"""
import functools,http.server,threading,os,json
from pathlib import Path
import chess
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait,Select
from selenium.webdriver.support import expected_conditions as EC
ROOT=Path(__file__).resolve().parents[1]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
line="a2a4 h7h5 a4a5 h5h4 a5a6 h4h3 a6b7 h3g2 b7a8q".split()
b=chess.Board()
positions=[b.board_fen()]
for u in line:
 m=chess.Move.from_uci(u)
 assert m in b.legal_moves,u
 b.push(m);positions.append(b.board_fen())
seed={"schema":1,"courses":[{"id":"native-drag","name":"Native drag QA","color":"white","chapters":[{"id":"ch","name":"Main","sections":[{"id":"sec","name":"General","variations":[{"id":"v","name":"Promotion fixture","path":line}]}]}]}]}
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=os.environ.get("CHESSLAB_INPUT_PUBLIC",f"http://127.0.0.1:{server.server_port}/").rstrip("/")+"/"
 d=webdriver.Safari()
 try:
  assert d.capabilities.get("browserName","").lower()=="safari",d.capabilities
  print("NATIVE_INPUT_SAFARI_VERSION",d.capabilities.get("browserVersion"),flush=True)
  d.set_window_size(1000,850)
  w=WebDriverWait(d,30)
  def js(s,*args):return d.execute_script(s,*args)
  def wait(s):return w.until(lambda _:js("return "+s))
  def click(s):w.until(EC.element_to_be_clickable((By.CSS_SELECTOR,s))).click()
  def square(s):return w.until(EC.element_to_be_clickable((By.CSS_SELECTOR,'#board [data-square="'+s+'"]')))
  def ready():wait("document.querySelector('#board')?.dataset.clDrag==='ready' && document.querySelectorAll('#board button').length===64")
  def drag(a,z,cancel=False):
   src=square(a);dst=square(z)
   js("arguments[0].scrollIntoView({block:'center',inline:'nearest'})",d.find_element(By.ID,"board"))
   actions=ActionChains(d).move_to_element(src).click_and_hold().pause(.1)
   if cancel:actions.move_to_element_with_offset(src,8,0).pause(.1)
   actions.move_to_element(dst).pause(.15).release().perform()
   wait("!document.querySelector('.cl-drag-piece')")
  d.get(base+"openings/studio.html?draft=1&root=start&manual=1");ready()
  assert js("return document.querySelector('#analysis-mode').value")== "hybrid"
  assert js("return document.querySelector('#auto-analyse').checked && !document.querySelector('#auto').checked")
  assert js("return [...document.querySelectorAll('input[id^=db-]:checked')].map(e=>e.id)")==["db-masters"]
  initial=js("return document.querySelector('#fen').textContent")
  drag("e2","e2",cancel=True)
  assert js("return document.querySelector('#fen').textContent")==initial
  drag("e2","e4")
  wait("document.querySelector('#history').textContent.includes('e4')")
  click('#board [data-square="e7"]');click('#board [data-square="e5"]')
  wait("document.querySelector('#history').textContent.includes('e5')")
  print("NATIVE_SAFARI_STUDIO_DRAG_CLICK_CANCEL_PASS",flush=True)
  js("localStorage.clear();localStorage.setItem('chesslab-repertoire-courses-v1',arguments[0]);localStorage.setItem('chesslab-auto-next-v1','no')",json.dumps(seed))
  d.get(base+"learning/line.html?course=native-drag&phase=learn");ready()
  for i in range(0,8,2):
   wait("document.querySelector('#board').dataset.fen.split(' ')[0]==="+json.dumps(positions[i]))
   drag(line[i][:2],line[i][2:4])
   wait("document.querySelector('#board').dataset.fen.split(' ')[0]==="+json.dumps(positions[i+2]))
  drag("b7","a8")
  wait("!document.querySelector('#promotion').hidden")
  assert js("return document.querySelector('#board').dataset.fen.split(' ')[0]")==positions[8]
  click("#cancel")
  wait("document.querySelector('#promotion').hidden")
  assert js("return document.querySelector('#board').dataset.fen.split(' ')[0]")==positions[8]
  drag("b7","a8")
  wait("!document.querySelector('#promotion').hidden")
  Select(d.find_element(By.ID,"piece")).select_by_value("q")
  click("#promote")
  wait("document.querySelector('#board').dataset.fen.split(' ')[0]==="+json.dumps(positions[9]))
  wait("document.querySelector('#status').textContent==='Line learned.'")
  print("NATIVE_SAFARI_LEARN_DRAG_PROMOTION_PASS",flush=True)
 finally:d.quit()
