/* Conservative per-tab resource policy. Browser hints are not free-memory
 * measurements; unknown hardware keeps one worker. No server compute. */
export function engineResources({cores=globalThis.navigator?.hardwareConcurrency,memory=globalThis.navigator?.deviceMemory,coarse=globalThis.matchMedia?.("(pointer: coarse)")?.matches??true}={}){
 const cpu=Number.isFinite(cores)&&cores>=1?Math.floor(cores):1;
 const ram=Number.isFinite(memory)&&memory>0?memory:null;
 const workers=!coarse&&cpu>=4&&(ram===null||ram>=4)?2:1;
 // 16 MiB hash per worker is deliberately conservative when memory is unknown.
 // Stockfish WASM and NNUE require additional memory beyond this hash budget.
 const hashMb=workers===2&&ram!==null&&ram>=8?32:16;
 return Object.freeze({workers,hashMb,totalHashMb:workers*hashMb});
}
