/* A presentation-only mode: never changes the active session, graph, move or clock. */
(()=>{const toggle=document.querySelector(".monk-toggle"),exit=document.querySelector(".monk-exit");if(!toggle||!exit)return;let on=false;
 function set(v){on=!!v;document.documentElement.classList.toggle("cl-monk",on);toggle.setAttribute("aria-pressed",String(on));exit.hidden=!on;try{sessionStorage.setItem("chesslab-monk-mode-v1",on?"1":"0")}catch{}if(on)exit.focus({preventScroll:true});else toggle.focus({preventScroll:true})}
 toggle.onclick=()=>set(!on);exit.onclick=()=>set(false);
 document.addEventListener("keydown",e=>{if(e.defaultPrevented||e.ctrlKey||e.altKey||e.metaKey||/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)||e.target.isContentEditable||document.querySelector("dialog[open]"))return;if(e.key==="Escape"&&on){e.preventDefault();set(false)}else if(e.key.toLowerCase()==="m"){e.preventDefault();set(!on)}});
 try{if(new URLSearchParams(location.search).get("monk")==="1")set(true)}catch{}
})();
