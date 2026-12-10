"""One low-rate real-browser query per provider, then schema/legal validation."""
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 browser=pw.chromium.launch();page=browser.new_page()
 page.goto("https://sivaramambikasaran.com/chesslab/openings/?manual=1",wait_until="networkidle")
 result=page.evaluate("""async()=>{
 const {makeGame,parseMasters,PILOT}=await import('./model.mjs?v=multi14'),g=makeGame(PILOT);
 const inputs=[['classic','https://classicchess.com/api/v1/opening-explorer/',{source_key:'masterdb',moves:'50',topGames:'0'}],['online','https://explorer.lichess.ovh/lichess',{ratings:'2500',speeds:'blitz,rapid,classical',moves:'256',topGames:'0',recentGames:'0'}]];
 const out=[];
 for(const [id,base,params] of inputs){
  const u=new URL(base);u.searchParams.set('fen',g.fen());for(const [k,v] of Object.entries(params))u.searchParams.set(k,v);
  const t=performance.now();try{const r=await fetch(u,{signal:AbortSignal.timeout(10000),credentials:'omit',cache:'no-store'});const body=await r.text();
   if(!r.ok){out.push({id,status:r.status,ms:performance.now()-t,body:body.slice(0,400)});continue}
   const raw=JSON.parse(body);try{const data=parseMasters(raw,g);out.push({id,status:r.status,ms:performance.now()-t,total:data.total,top:data.top,keys:Object.keys(raw)})}catch(e){out.push({id,status:r.status,ms:performance.now()-t,error:e.message,body:body.slice(0,1500)})}
  }catch(e){out.push({id,error:e.message,ms:performance.now()-t})}
 }
 return out
 }""")
 print("MULTIDB_PUBLIC_PROVIDER_PROBE",json.dumps(result),flush=True)
 browser.close()
