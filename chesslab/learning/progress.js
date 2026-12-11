/* Independent, versioned Learn/Train progress. A revision identifies exact content,
not its title or location. Never infer mastery from an old practice/exam record. */
(function(root){
const KEY="chesslab-learning-v1";
function read(storage=root.localStorage){const raw=storage.getItem(KEY);if(!raw)return {};const d=JSON.parse(raw);if(!d||typeof d!=="object"||Array.isArray(d))throw Error("Invalid learning progress");return d}
function state(scope,id,revision,storage=root.localStorage){const d=read(storage),r=Object.hasOwn(d,scope)&&Object.hasOwn(d[scope],id)?d[scope][id]:null;return r?.revision===revision?{learned:r.learned===true,trained:r.learned===true&&r.trained===true}:{learned:false,trained:false}}
function record(scope,id,revision,phase,{complete=false,clean=false}={},storage=root.localStorage){if(!["learn","train"].includes(phase)||!complete||phase==="train"&&!clean)return false;const d=read(storage),old=state(scope,id,revision,storage);if(phase==="train"&&!old.learned)return false;const group=Object.hasOwn(d,scope)?d[scope]:{};Object.defineProperty(group,id,{value:{revision,learned:true,trained:old.trained||phase==="train"},enumerable:true,writable:true,configurable:true});Object.defineProperty(d,scope,{value:group,enumerable:true,writable:true,configurable:true});storage.setItem(KEY,JSON.stringify(d));return true}
function summary(scope,items,storage=root.localStorage){let learned=0,trained=0;for(const x of items){const s=state(scope,x.id,x.revision,storage);learned+=Number(s.learned);trained+=Number(s.trained)}return {total:items.length,learned,trained,unlearned:items.length-learned,untrained:items.length-trained}}
function queue(scope,items,phase,storage=root.localStorage){return items.filter(x=>state(scope,x.id,x.revision,storage).learned===(phase==="train")).sort((a,b)=>phase==="train"?Number(state(scope,a.id,a.revision,storage).trained)-Number(state(scope,b.id,b.revision,storage).trained):0)}
root.ChessLabLearning={KEY,state,record,summary,queue};
})(globalThis);
