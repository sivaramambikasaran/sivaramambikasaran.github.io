"""Catalogue browser checks with genuine corpus IDs and seeded existing review schemas."""
import functools, http.server, json, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from build_course_index import index
ROOT = Path(__file__).resolve().parent
ids = json.loads((ROOT / "course-index.json").read_text())
assert ids == index()
assert len(ids["kpk"]) == 218 and len(ids["kpkp"]) == 255
Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width":1280,"height":900})
        errors=[]; external=[]
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("https://tablebase.lichess.ovh/**",lambda route:(external.append(route.request.url),route.abort()))
        page.goto(url)
        page.wait_for_function("document.querySelectorAll('progress').length===2")
        assert page.url==url
        assert page.locator(".course-card").count()==5
        assert page.locator(".cover-board span").count()==320
        page.wait_for_function("Array.from(document.querySelectorAll('.cover-board img')).every(i=>i.complete&&i.naturalWidth>0)")
        assert page.locator("#course-total").inner_text()=="3"
        assert page.locator("#exercise-total").inner_text()=="473"
        for course,count in (("kpk",218),("kpkp",255)):
            card=page.locator('[data-course="'+course+'"]')
            assert card.locator("progress").get_attribute("max")==str(count)
            assert card.locator("progress").get_attribute("value")=="0"
            assert card.get_by_role("link",name="Learn",exact=True).count()==0 and card.get_by_role("link",name="Train",exact=True).count()==1
            card.locator(".catalogue-advanced").evaluate("(e)=>e.open=true")
            assert card.get_by_role("link",name="Start course").count()==1
            assert card.get_by_role("link",name=f"Review due / new ({count})").count()==1
        assert page.locator('[data-course="kppk"] a').count()==0
        assert page.locator('[data-course="kppkp"] a').count()==0
        assert page.evaluate("localStorage.length")==0
        # Store exactly the schema previously used by both trainers, including an obsolete ID.
        seed=page.evaluate("""ids=>{let now=Date.now(),out={};for(let [course,key] of [['kpk','chesslab-v2'],['kpkp','chesslab-kpkp-v1']]){
          let [a,b,c]=ids[course],reviews={[a]:{streak:1,due:now+86400000,success:true},[b]:{streak:0,due:now-1000,success:false},[c]:{streak:2,due:now-1000,success:true},obsolete:{streak:1,due:now-1000,success:true}};
          out[key]=JSON.stringify({reviews,cycle:null,archive:[]});localStorage.setItem(key,out[key]);}return out}""",ids)
        page.reload();page.wait_for_function("document.querySelectorAll('progress').length===2")
        for course,count in (("kpk",218),("kpkp",255)):
            card=page.locator('[data-course="'+course+'"]')
            assert card.locator("progress").get_attribute("value")=="2"
            card.locator(".catalogue-advanced").evaluate("(e)=>e.open=true")
            assert card.locator(".metric strong").all_inner_texts()==["3","2",str(count-3)]
            assert card.get_by_role("link",name=f"Review due / new ({count-1})").count()==1
            assert "67%" in card.locator(".accuracy").inner_text()
        assert page.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))")==seed
        page.locator("#origin-filter").select_option("classic")
        assert page.locator(".course-card").count()==1
        classic=page.locator('[data-course="capablanca"]')
        assert classic.get_by_role("link",name="Open course").get_attribute("href")=="classics/capablanca/course.html"
        assert "3 available chapters" in classic.inner_text()
        page.locator("#course-search").fill("opposition")
        assert page.locator(".course-card").count()==1
        page.locator("#course-search").fill("")
        classic.get_by_role("link",name="Open course").click()
        assert page.locator(".chapter").count()==3
        for n,study,practice,recall in [(1,"./","practice.html","recall.html"),(2,"chapter2.html","practice2.html","recall2.html"),(3,"chapter3.html","middlegame-pilot.html?example=CF1921-III-17-43","recall3.html")]:
            ch=page.locator(f'[data-chapter="{n}"]')
            assert ch.get_by_role("link",name="Learn",exact=True).get_attribute("href").endswith(f"chapter={n}&phase=learn")
            assert ch.locator("details").count()==0
            assert ch.locator(".chapter-actions a").all_inner_texts()==["Learn","Train","Flashcards"]
            assert ch.get_by_role("link",name="Flashcards").get_attribute("href").endswith(f"flashcards.html?chapter={n}")
        assert page.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))")==seed
        # Existing classical keys are read unchanged; latest completed exact
        # result and distinct attempted middlegame roots have different meanings.
        classic_seed=page.evaluate("""()=>{const rows={
          'chesslab-capablanca-practice-v1':[{id:'CF1921-I-03-009',success:true,unassisted:true}],
          'chesslab-capablanca-II-practice-v1':[{id:'CF1921-II-15-39',success:true,unassisted:true},{id:'CF1921-II-16-40',success:true,unassisted:true},{id:'CF1921-II-16-40',success:false,unassisted:false}],
          'chesslab-middlegame-practice-pilot-v1':[{id:'CF1921-III-17-43',ended:'horizon'},{id:'CF1921-III-17-43',ended:'win'},{id:'CF1921-III-18-47',ended:'horizon'},{id:'CF1921-I-05-012',ended:'horizon'}]};
          const out={};for(const [k,v] of Object.entries(rows)){out[k]=JSON.stringify(v);localStorage.setItem(k,out[k])}return out}""")
        page.goto(url+"classics/capablanca/legacy.html")
        for n,study,practice,recall in [(1,"./","practice.html","recall.html"),(2,"chapter2.html","practice2.html","recall2.html"),(3,"chapter3.html","middlegame-pilot.html?example=CF1921-III-17-43","recall3.html")]:
            ch=page.locator(f'[data-chapter="{n}"]')
            assert ch.get_by_role("link",name="Historical study").get_attribute("href")==study
            assert ch.get_by_role("link",name="Modern practice / exam").get_attribute("href")==practice
            assert ch.get_by_role("link",name="Historical recall").get_attribute("href")==recall
        assert page.locator("#chapter-1-progress").text_content().strip().startswith("1 / 10")
        assert page.locator("#chapter-2-progress").text_content().strip().startswith("1 / 4")
        assert page.locator("#chapter-3-progress").text_content().strip().startswith("2 / 7")
        assert page.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))")==dict(seed,**classic_seed)
        page.evaluate("keys=>keys.forEach(k=>localStorage.removeItem(k))",list(classic_seed))
        page.goto(url+"classics/capablanca/course.html")
        page.set_viewport_size({"width":375,"height":812})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=str(ROOT/"catalogue-capablanca-qa.png"),full_page=True)
        for n,study in [(1,"index.html"),(2,"chapter2.html"),(3,"chapter3.html")]:
            page.goto(url+"classics/capablanca/"+study)
            page.wait_for_function("document.querySelectorAll('#board button').length===64")
            page.get_by_role("link",name="Course chapters").click()
            assert page.locator(".chapter").count()==3
        page.get_by_role("link",name="All courses").click()
        page.wait_for_function("document.querySelectorAll('progress').length===2")
        page.set_viewport_size({"width":1280,"height":900})
        page.locator("#origin-filter").select_option("all")
        page.locator("#course-search").fill("two pawns")
        assert page.locator(".course-card").count()==2
        page.locator("#course-search").fill("")
        page.screenshot(path=str(ROOT/"catalogue-desktop-qa.png"),full_page=True)
        page.set_viewport_size({"width":375,"height":812})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=str(ROOT/"catalogue-mobile-qa.png"),full_page=True)
        # The deep links select the actual next root/queue; no progress is recorded by navigation.
        for course in ("kpk","kpkp"):
            card=page.locator('[data-course="'+course+'"]')
            card.locator(".catalogue-advanced").evaluate("(e)=>e.open=true")
            card.get_by_role("link",name="Continue learning").click()
            page.wait_for_function("typeof p!=='undefined' && !!p")
            assert page.evaluate("p.id")==ids[course][1]
            assert page.locator("#mode").input_value()=="all"
            page.get_by_role("link",name="All courses").click()
            page.wait_for_function("document.querySelectorAll('progress').length===2")
            card=page.locator('[data-course="'+course+'"]')
            card.locator(".catalogue-advanced").evaluate("(e)=>e.open=true")
            card.get_by_role("link",name="Review due / new",exact=False).click()
            page.wait_for_function("typeof p!=='undefined' && !!p")
            assert page.evaluate("p.id")==ids[course][1]
            assert page.locator("#mode").input_value()=="due"
            assert page.evaluate("list.length")==len(ids[course])-1
            assert page.evaluate("list.slice(0,2).map(a=>a.id)")==ids[course][1:3]
            assert ids[course][0] not in page.evaluate("list.map(a=>a.id)")
            page.get_by_role("link",name="All courses").click()
            page.wait_for_function("document.querySelectorAll('progress').length===2")
        assert page.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))")==seed
        # Storage denied/corrupt must not be confused with zero progress or block opening.
        page.evaluate("localStorage.setItem('chesslab-v2','broken json')")
        page.reload();page.wait_for_function("document.querySelectorAll('progress').length===1")
        assert "Progress unavailable" in page.locator('[data-course="kpk"] .catalogue-advanced').text_content()
        assert page.locator('[data-course="kpk"] a').count()==3
        assert not errors,errors
        assert not external,external
        browser.close()
print("PASS: course catalogue, corpus IDs, read-only real progress, filters, artwork, direct links, review queue, responsive layout, invalid storage and no external tablebase requests")
