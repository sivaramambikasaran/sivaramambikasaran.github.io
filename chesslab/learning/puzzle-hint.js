/* Two-stage, non-interactive hint for exact puzzle trainers. Board squares
 * declare their displayed coordinates; geometry follows their actual order.
 * No selection or target markers are changed by revealing a hint. */
(function(root){
 const NS="http://www.w3.org/2000/svg";
 function create(){
  let level=0,move="";
  function clear(){level=0;move=""}
  function reveal(uci){if(!/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(uci)||level===2)return false;if(!level)move=uci;if(move!==uci)return false;level++;return true}
  function draw(board,active){
   board.querySelector(".learning-arrow")?.remove();board.querySelectorAll(".hint-source").forEach(n=>n.classList.remove("hint-source"));
   if(!active||!level)return;
   const cells=Array.from(board.querySelectorAll("button[data-square]")),a=cells.findIndex(n=>n.dataset.square===move.slice(0,2)),b=cells.findIndex(n=>n.dataset.square===move.slice(2,4));
   if(cells.length!==64||a<0||b<0||a===b)return;
   cells[a].classList.add("hint-source");if(level===1)return;
   const x=a%8+.5,y=(a>>3)+.5,dx=b%8+.5-x,dy=(b>>3)+.5-y,d=Math.hypot(dx,dy),u=dx/d,v=dy/d,tx=x+dx-.12*u,ty=y+dy-.12*v,bx=tx-.34*u,by=ty-.34*v;
   const poly=document.createElementNS(NS,"polygon");poly.setAttribute("points",[[x-.085*v,y+.085*u],[bx-.085*v,by+.085*u],[bx-.21*v,by+.21*u],[tx,ty],[bx+.21*v,by-.21*u],[bx+.085*v,by-.085*u],[x+.085*v,y-.085*u]].map(p=>p.join(",")).join(" "));
   const svg=document.createElementNS(NS,"svg");svg.setAttribute("class","learning-arrow");svg.setAttribute("viewBox","0 0 8 8");svg.setAttribute("aria-hidden","true");svg.dataset.from=move.slice(0,2);svg.dataset.to=move.slice(2,4);svg.dataset.promotion=move[4]||"";svg.append(poly);board.append(svg)
  }
  function button(el,active){el.disabled=!active||level===2;el.textContent=level===0?"Hint":level===1?"Show move":"Move shown"}
  return {clear,reveal,draw,button,get level(){return level},get move(){return move}}
 }
 root.ChessLabPuzzleHint={create}
})(globalThis);
