/* Shared puzzle phase: new exercises to Learn, learned exercises to Train.
 * Old exam, cycle and due-review routes remain unchanged. */
(function(root){
 const phase=new URLSearchParams(location.search).get("phase");if(!["learn","train"].includes(phase))return;
 document.documentElement.classList.add("cl-primary-training");
 const P=root.ChessLabLearning;
 let scope="",items=[],current=null;
 function item(p){return {id:p.id,revision:p.id}} // generated stable puzzle ID identifies root/objective
 function configure(name,rows){scope=name;items=rows.map(item)}
 function queue(rows){return P.queue(scope,rows.map(item),phase).map(x=>rows.find(r=>r.id===x.id))}
 function record(p,complete,clean){if(!p||!complete)return;try{P.record(scope,p.id,p.id,phase,{complete,clean})}catch{}update()}
 function update(){const node=document.getElementById("primary-progress");if(!node)return;try{const s=P.summary(scope,items);node.textContent=s.learned+" learned · "+s.unlearned+" not learned · "+s.trained+" trained · "+s.untrained+" not trained"}catch{node.textContent="Progress unavailable"}}
 function mount(){const main=document.querySelector("main"),head=main.querySelector("header"),nav=document.createElement("div");nav.className="primary-mode";const links=[["Courses","../"],[phase==="learn"?"Train":"Learn","?phase="+(phase==="learn"?"train":"learn")],["Advanced","?mode=continue"]];for(const [name,href] of links){const a=document.createElement("a");a.textContent=name;a.href=href;nav.append(a)}head.append(nav);const p=document.createElement("p");p.id="primary-progress";p.className="primary-progress";head.after(p);head.querySelector("h1").prepend(phase==="learn"?"Learn · ":"Train · ");update()}
 root.ChessLabPuzzlePhase={phase,configure,queue,record,update};
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",mount,{once:true});else mount()
})(globalThis);
