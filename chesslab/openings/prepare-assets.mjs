import fs from "node:fs";
import path from "node:path";
const dest="vendor";fs.mkdirSync(dest,{recursive:true});
fs.copyFileSync("node_modules/chess.js/dist/esm/chess.js",dest+"/chess.mjs");
const sf="node_modules/stockfish",bin=sf+"/bin";
for(const name of ["stockfish-19-lite-single.js","stockfish-19-lite-single.wasm"])fs.copyFileSync(path.join(bin,name),dest+"/"+name);
for(const [pkg,out] of [["chess.js","chess-license.txt"],["stockfish","stockfish-license.txt"]]){
 const dir="node_modules/"+pkg;
 const license=fs.readdirSync(dir).find(n=>/^(license|copying)(\.|$)/i.test(n));
 if(!license)throw Error("Missing license for "+pkg);
 fs.copyFileSync(path.join(dir,license),dest+"/"+out);
}
console.log("Pinned local worker and chess rules assets prepared for testing.");
