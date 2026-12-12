// Pointer-driven piece dragging. Taps and keyboard clicks retain existing behavior.
// A fixed, compositor-positioned ghost follows the pointer; no chess calculation
// or layout read occurs during pointermove. The existing legal move handler owns drop.
export function attachBoardDrag(board,{canStart,drop,cancel=()=>{}}){
 if(!board||board.dataset.clDrag==="ready")return;
 board.dataset.clDrag="ready";let drag=null,suppress=false;
 board.addEventListener("dragstart",e=>e.preventDefault());
 board.addEventListener("click",e=>{if(suppress){suppress=false;e.preventDefault();e.stopImmediatePropagation()}},true);
 board.addEventListener("pointerdown",e=>{
  suppress=false;if(drag||!e.isPrimary||e.button!==0)return;
  const square=e.target.closest("button[data-square]"),img=square?.querySelector("img");
  if(!square||square.disabled||!img||!canStart(square.dataset.square))return;
  drag={id:e.pointerId,from:square.dataset.square,img,x:e.clientX,y:e.clientY,ghost:null};
 });
 function cleanup(){if(!drag)return;drag.img.classList.remove("cl-drag-source");drag.ghost?.remove();drag=null}
 window.addEventListener("pointermove",e=>{
  if(!drag||drag.id!==e.pointerId)return;
  if(!drag.img.isConnected){cleanup();return}
  if(!drag.ghost){
   if(Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<5)return;
   const rect=drag.img.getBoundingClientRect(),ghost=drag.img.cloneNode(false);
   ghost.className="cl-drag-piece";ghost.alt="";ghost.draggable=false;ghost.style.width=rect.width+"px";ghost.style.height=rect.height+"px";
   document.body.append(ghost);drag.ghost=ghost;drag.img.classList.add("cl-drag-source");
   try{board.setPointerCapture(e.pointerId)}catch{}
  }
  drag.ghost.style.transform="translate3d("+e.clientX+"px,"+e.clientY+"px,0) translate(-50%,-50%)";
  e.preventDefault();
 });
 window.addEventListener("pointerup",e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const active=drag.ghost,from=drag.from,valid=drag.img.isConnected,to=document.elementFromPoint(e.clientX,e.clientY)?.closest("button[data-square]");
  cleanup();if(!active)return;
  suppress=true;e.preventDefault();if(valid&&to&&board.contains(to)&&!to.disabled&&to.dataset.square!==from&&canStart(from))drop(from,to.dataset.square);else cancel();
  setTimeout(()=>{suppress=false},0);
 });
 window.addEventListener("pointercancel",e=>{if(drag?.id===e.pointerId){cleanup();cancel()}});
 board.addEventListener("lostpointercapture",e=>{if(e.target===board&&drag?.id===e.pointerId){cleanup();cancel()}});
 window.addEventListener("blur",()=>{if(drag){cleanup();cancel()}});
 window.addEventListener("pagehide",cleanup);
}
