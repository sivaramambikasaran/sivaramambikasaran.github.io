/* Independent, versioned Learn/Train progress. A revision identifies exact content,
not its title or location. Never infer mastery from an old practice/exam record. */
(function(root){
const KEY="chesslab-learning-v1";
function read(storage=root.localStorage){const raw=storage.getItem(KEY);if(!raw)return {};const d=JSON.parse(raw);if(!d||typeof d!=="object"||Array.isArray(d))throw Error("Invalid learning progress");return d}
function state(scope,id,revision,storage=root.localStorage){const d=read(storage),r=Object.hasOwn(d,scope)&&Object.hasOwn(d[scope],id)?d[scope][id]:null;return r?.revision===revision?{learned:r.learned===true,trained:r.trained===true}:{learned:false,trained:false}}
function record(scope,id,revision,phase,{complete=false,clean=false,puzzle=false}={},storage=root.localStorage){const learning=phase==="learn"||phase==="relearn",training=phase==="train"||phase==="retrain";if(!learning&&!training||puzzle&&learning||!complete||training&&!clean)return false;const d=read(storage),old=state(scope,id,revision,storage);if(training&&!puzzle&&!old.learned)return false;const group=Object.hasOwn(d,scope)?d[scope]:{};Object.defineProperty(group,id,{value:{revision,learned:!puzzle&&(old.learned||learning),trained:old.trained||training},enumerable:true,writable:true,configurable:true});Object.defineProperty(d,scope,{value:group,enumerable:true,writable:true,configurable:true});storage.setItem(KEY,JSON.stringify(d));return true}
function summary(scope,items,storage=root.localStorage){let learned=0,trained=0;for(const x of items){const s=state(scope,x.id,x.revision,storage);learned+=Number(s.learned);trained+=Number(s.trained)}return {total:items.length,learned,trained,unlearned:items.length-learned,untrained:items.length-trained}}
function queue(scope,items,phase,storage=root.localStorage,{puzzle=false}={}){return items.filter(x=>{const s=state(scope,x.id,x.revision,storage);if(puzzle)return phase==="retrain"?s.trained:phase==="train"&&!s.trained;return phase==="learn"?!s.learned:phase==="relearn"?s.learned:phase==="train"?s.learned&&!s.trained:phase==="retrain"&&s.learned&&s.trained})}
function action(scope,items,kind,storage=root.localStorage){const s=summary(scope,items,storage),again=s.total>0&&(kind==="learn"?s.learned:s.trained)===s.total;return again?"re"+kind:kind}
function label(phase){return phase[0].toUpperCase()+phase.slice(1)}
root.ChessLabLearning={KEY,state,record,summary,queue,action,label};
})(globalThis);
