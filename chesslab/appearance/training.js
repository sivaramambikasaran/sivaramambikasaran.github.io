/* Shared presentation and sequence controller. Never grades or invents moves.
 * Auto-next is opt-in, stored locally, and triggered only by explicit
 * completion events from the trainer after recording the attempt. */
(()=>{const key="chesslab-auto-next-v1";let auto=false,monk=false,config=null,timer=null,generation=0,ui=null;
try{auto=localStorage.getItem(key)==="yes"}catch{}
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n};
function cancel(){generation++;clearTimeout(timer);timer=null}
function can(){try{return !!config?.canNext()}catch{return false}}
function skipAvailable(){try{return !!config?.canSkip?.()}catch{return false}}
function sync(){if(ui){if(monk&&ui.panel.hidden)setMonk(false);ui.next.hidden=!config;ui.next.disabled=!can();ui.skip.hidden=!skipAvailable();ui.label.hidden=!config;ui.auto.checked=auto;
 if(monk){const objective=document.getElementById("objective"),feedback=document.getElementById("feedback");ui.context.textContent=[objective&&!ui.panel.contains(objective)?objective.textContent:"",feedback&&!ui.panel.contains(feedback)?feedback.textContent:""].filter(Boolean).join(" · ")}
}}
function skipItem(){cancel();if(skipAvailable())config.skip();sync()}
function advance(){cancel();if(can())config.advance();sync()}
function completed(){sync();if(!auto||!can()||timer!==null)return;const at=generation;timer=setTimeout(()=>{timer=null;if(at===generation&&auto&&can())advance()},0)}
function setMonk(v){monk=!!v;document.documentElement.classList.toggle("cl-monk",monk);if(ui){ui.toggle.setAttribute("aria-pressed",String(monk));ui.toggle.textContent=monk?"Exit Monk Mode":"Monk Mode";ui.exit.hidden=!monk;ui.toggle.hidden=monk;sync();const target=monk?ui.exit:ui.toggle;target.focus({preventScroll:true})}}
function mount(){const board=document.getElementById("board");if(!board)return;const main=board.closest("main"),panel=board.closest(".board-panel")||board.closest(".layout>section");if(!main||!panel)return;
main.classList.add("cl-training-page");panel.classList.add("cl-training-board");const layout=board.closest(".layout");layout?.classList.add("cl-training-layout");
const bar=el("div","cl-training-toolbar"),toggle=main.querySelector(".monk-toggle")||el("button","monk-toggle","Monk Mode"),exit=main.querySelector(".monk-exit")||el("button","monk-exit","Exit Monk Mode"),next=el("button","cl-next-item","Next exercise / variation"),skip=el("button","cl-skip-item","Skip to next"),context=el("p","cl-monk-context"),label=el("label","cl-auto-next"),check=el("input");check.type="checkbox";check.checked=auto;label.append(check," Auto-next");toggle.type=exit.type=next.type=skip.type="button";skip.title="Leave this item without claiming a solve; no confirmation";context.setAttribute("aria-hidden","true");toggle.setAttribute("aria-pressed","false");toggle.title="Monk Mode (M)";exit.title="Exit Monk Mode (Esc)";exit.hidden=true;
// Keep the existing opening header control; add board-side control elsewhere.
if(!toggle.isConnected)bar.append(toggle);bar.append(next,skip,label,context);board.insertAdjacentElement("afterend",bar);
if(!exit.isConnected)main.append(exit);ui={toggle,exit,next,skip,context,label,auto:check,panel};
toggle.onclick=()=>setMonk(!monk);exit.onclick=()=>setMonk(false);next.onclick=advance;skip.onclick=skipItem;check.onchange=()=>{auto=check.checked;try{localStorage.setItem(key,auto?"yes":"no")}catch{}if(!auto)cancel();sync()};
document.addEventListener("keydown",e=>{if(e.defaultPrevented||e.ctrlKey||e.altKey||e.metaKey||e.repeat||/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)||e.target.isContentEditable||document.querySelector("dialog[open]"))return;if(e.key==="Escape"&&monk){e.preventDefault();setMonk(false)}else if(e.key.toLowerCase()==="m"&&!panel.hidden){e.preventDefault();setMonk(!monk)}});
sync();if(new URLSearchParams(location.search).get("monk")==="1"&&!panel.hidden)setMonk(true)
}
window.ChessLabTraining={configure(c){cancel();config=c;sync()},reset(){cancel();sync()},sync,completed,setMonk,monk:()=>monk};
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",mount,{once:true});else mount();
})();
