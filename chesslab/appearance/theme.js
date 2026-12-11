/* Shared synchronous bootstrap; preferences never touch training state. */
(function(){
"use strict";
const base=new URL("./",document.currentScript.src),key="chesslab-appearance-v1",palettes={green:"Classic Green",blue:"Blue Gray",wood:"Wood",orange:"ChessLab Orange",magenta:"ChessLab Magenta"},values={board:palettes,site:palettes,contrast:{high:"High",medium:"Medium",low:"Low"},pieces:{cburnett:"Cburnett (Classic)",merida:"Merida",chessnut:"Chessnut",mpchess:"MPChess",rhosgfx:"RhosGFX"}};
const defaults=Object.freeze({board:"green",site:"green",contrast:"medium",pieces:"cburnett"});
function normalize(raw){const v={...defaults};for(const k of Object.keys(defaults)){const x=(k==="site"||k==="board")&&raw?.[k]==="purple"?"magenta":raw?.[k];if(typeof x==="string"&&Object.hasOwn(values[k],x))v[k]=x};return v}
function load(){try{return normalize(JSON.parse(localStorage.getItem(key)))}catch{return {...defaults}}}
let prefs=load(),dialog=null,fields={};
function piece(code,fallback){if(!/^[wb][KQRBNP]$/.test(code))throw Error("Invalid piece code");return prefs.pieces==="cburnett"?(fallback||new URL("../v02/pieces/"+code+".svg",base).href):new URL("pieces/"+prefs.pieces+"/"+code+".svg",base).href}
function apply(){const h=document.documentElement;h.dataset.clBoard=prefs.board;h.dataset.clSite=prefs.site;h.dataset.clContrast=prefs.contrast;h.dataset.clPieces=prefs.pieces}
function refresh(){for(const img of document.querySelectorAll("#board img,.cover-board img,#promotions img,#promotion img,.cl-preview img")){const code=img.getAttribute("src")?.match(/(?:^|\/)([wb][KQRBNP])\.svg(?:\?.*)?$/)?.[1];if(!code)continue;const next=piece(code);if(img.src!==next)img.src=next}}
function sync(){apply();for(const k of Object.keys(fields))fields[k].value=prefs[k];refresh()}
function set(raw){prefs=normalize(raw);let stored=true;try{localStorage.setItem(key,JSON.stringify(prefs))}catch{stored=false}sync();if(dialog)dialog.querySelector(".cl-appearance-status").textContent=stored?"Saved on this browser.":"Storage unavailable; changes apply to this page only."}
window.ChessLabAppearance=Object.freeze({piece,defaults,get:()=>({...prefs}),set});apply();
window.addEventListener("storage",e=>{if(e.key===key||e.key===null){prefs=load();sync()}});
function el(tag,text,cls){const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;return e}
function mount(){
 if(document.querySelector(".cl-appearance-trigger"))return;
 const trigger=el("button","Appearance","cl-appearance-trigger");trigger.type="button";trigger.setAttribute("aria-haspopup","dialog");
 const home=new URL("../",base),pathname=location.pathname,params=new URLSearchParams(location.search),opening=pathname.startsWith(new URL("openings/",home).pathname)||(pathname.startsWith(new URL("learning/",home).pathname)&&params.has("course")),creating=pathname===new URL("openings/studio.html",home).pathname&&params.has("draft");
 const variation=new URL("openings/studio.html?draft=1&root=start&manual=1",home);
 const bar=el("div",null,"cl-global-header");bar.setAttribute("role","banner");
 const inner=el("div",null,"cl-global-inner"),brand=el("a","ChessLab","cl-global-brand brand");
 brand.href=home.href;const knight=el("img");knight.src=new URL("v02/pieces/bN.svg",home).href;knight.alt="";brand.prepend(knight);
 const nav=el("nav",null,"cl-global-nav");nav.setAttribute("aria-label","Main navigation");
 for(const [label,url,current] of [["Courses",new URL("#courses",home),!opening],["Opening repertoire",new URL("openings/",home),opening&&!creating],["Create variation",variation,creating]]){
  const a=el("a",label);a.href=url.href;if(current)a.setAttribute("aria-current","page");nav.append(a)
 }
 
 // Preserve contextual controls (course return, exam, lessons, Monk Mode); replace only duplicated global navigation.
 const old=document.querySelector("header.topbar");if(old)old.replaceWith(bar);else document.body.prepend(bar);
 for(const h of document.querySelectorAll("main header")){h.querySelectorAll(".cl-product-nav,.cl-brand-link,.opening-catalogue-link").forEach(n=>n.remove());for(const a of h.querySelectorAll("a")){if(["All courses","Courses","Openings","Opening repertoire","Opening catalogue","ChessLab home"].includes(a.textContent.trim())){const next=a.nextSibling;if(next?.nodeType===Node.TEXT_NODE&&/^\s*·\s*$/.test(next.textContent))next.remove();a.remove()}}for(const n of h.querySelectorAll("nav"))if(!n.querySelector("a,button,select,input"))n.remove()}
 inner.append(brand,nav,trigger);bar.append(inner);
 const measure=()=>document.documentElement.style.setProperty("--cl-header-height",bar.getBoundingClientRect().height+"px");
 if("ResizeObserver" in window)new ResizeObserver(measure).observe(bar);measure();
 if(prefs.pieces!=="cburnett")refresh();
 trigger.onclick=()=>{if(!dialog)buildDialog(trigger);sync();dialog.showModal()};
}
function buildDialog(trigger){
 dialog=el("dialog",null,"cl-appearance-dialog");dialog.setAttribute("aria-labelledby","cl-appearance-title");
 const title=el("h2","Appearance");title.id="cl-appearance-title";dialog.append(title,el("p","Choose website and board independently. Contrast applies to both."));
 for(const [k,label] of [["site","Website theme"],["board","Board theme"],["contrast","Contrast"],["pieces","Piece set"]]){
  const wrap=el("label",label),s=el("select");s.id="cl-appearance-"+k;fields[k]=s;for(const [v,name] of Object.entries(values[k])){const opt=el("option",name);opt.value=v;s.append(opt)}s.value=prefs[k];s.onchange=()=>set({...prefs,[k]:s.value});wrap.append(s);dialog.append(wrap)
 }
 const preview=el("div",null,"cl-preview");preview.setAttribute("aria-label","Piece and board theme preview");
 for(const [i,code] of [..."wb"].flatMap(c=>[..."KQRBNP"].map(p=>c+p)).entries()){const sq=el("span",null,(Math.floor(i/6)+i%6)%2?"dark":"light"),img=el("img");img.alt=(code[0]==="w"?"White ":"Black ")+({K:"king",Q:"queen",R:"rook",B:"bishop",N:"knight",P:"pawn"}[code[1]]);img.src=piece(code);sq.append(img);preview.append(sq)}
 const status=el("p","Preferences apply throughout ChessLab on this browser.","cl-appearance-status");status.setAttribute("role","status");
 const credits=el("a","Piece artwork and licenses");credits.href=new URL("credits.html",base).href;
 const actions=el("div",null,"cl-appearance-actions"),reset=el("button","Restore defaults"),close=el("button","Done");reset.type=close.type="button";reset.onclick=()=>set(defaults);close.onclick=()=>dialog.close();actions.append(reset,close);
 dialog.append(preview,status,credits,actions);document.body.append(dialog);dialog.addEventListener("close",()=>trigger.focus())
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",mount,{once:true});else mount()
})();
