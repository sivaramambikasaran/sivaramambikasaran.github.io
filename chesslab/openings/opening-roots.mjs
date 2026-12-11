/* Curated mainstream opening starting positions, not a frequency ranking or
 * a claim that each has a prepared course. SAN/ECO naming follows standard usage;
 * reference: https://github.com/lichess-org/chess-openings (CC0). */
import {Chess} from "./vendor/chess.mjs";
export const OPENINGS=[
 [
  "italian",
  "Italian Game",
  "C50",
  "e4 e5 Nf3 Nc6 Bc4",
  "Open games"
 ],
 [
  "ruy-lopez",
  "Ruy Lopez",
  "C60",
  "e4 e5 Nf3 Nc6 Bb5",
  "Open games"
 ],
 [
  "scotch",
  "Scotch Game",
  "C44",
  "e4 e5 Nf3 Nc6 d4",
  "Open games"
 ],
 [
  "petrov",
  "Petrov Defense",
  "C42",
  "e4 e5 Nf3 Nf6",
  "Open games"
 ],
 [
  "four-knights",
  "Four Knights Game",
  "C47",
  "e4 e5 Nf3 Nc6 Nc3 Nf6",
  "Open games"
 ],
 [
  "pilot",
  "Three Knights Opening",
  "C46",
  "e4 e5 Nf3 Nc6 Nc3",
  "Open games"
 ],
 [
  "vienna",
  "Vienna Game",
  "C25",
  "e4 e5 Nc3",
  "Open games"
 ],
 [
  "sicilian",
  "Sicilian Defense",
  "B20",
  "e4 c5",
  "Semi-open games"
 ],
 [
  "najdorf",
  "Sicilian Defense: Najdorf",
  "B90",
  "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6",
  "Semi-open games"
 ],
 [
  "dragon",
  "Sicilian Defense: Dragon",
  "B70",
  "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6",
  "Semi-open games"
 ],
 [
  "french",
  "French Defense",
  "C00",
  "e4 e6",
  "Semi-open games"
 ],
 [
  "caro-kann",
  "Caro-Kann Defense",
  "B10",
  "e4 c6",
  "Semi-open games"
 ],
 [
  "pirc",
  "Pirc Defense",
  "B07",
  "e4 d6 d4 Nf6 Nc3 g6",
  "Semi-open games"
 ],
 [
  "scandinavian",
  "Scandinavian Defense",
  "B01",
  "e4 d5",
  "Semi-open games"
 ],
 [
  "alekhine",
  "Alekhine Defense",
  "B02",
  "e4 Nf6",
  "Semi-open games"
 ],
 [
  "queens-gambit",
  "Queen's Gambit",
  "D06",
  "d4 d5 c4",
  "Closed games"
 ],
 [
  "qgd",
  "Queen's Gambit Declined",
  "D30",
  "d4 d5 c4 e6",
  "Closed games"
 ],
 [
  "qga",
  "Queen's Gambit Accepted",
  "D20",
  "d4 d5 c4 dxc4",
  "Closed games"
 ],
 [
  "slav",
  "Slav Defense",
  "D10",
  "d4 d5 c4 c6",
  "Closed games"
 ],
 [
  "semi-slav",
  "Semi-Slav Defense",
  "D43",
  "d4 d5 c4 c6 Nf3 Nf6 Nc3 e6",
  "Closed games"
 ],
 [
  "london",
  "London System",
  "D02",
  "d4 d5 Nf3 Nf6 Bf4",
  "Closed games"
 ],
 [
  "nimzo-indian",
  "Nimzo-Indian Defense",
  "E20",
  "d4 Nf6 c4 e6 Nc3 Bb4",
  "Indian defenses"
 ],
 [
  "kings-indian",
  "King's Indian Defense",
  "E60",
  "d4 Nf6 c4 g6",
  "Indian defenses"
 ],
 [
  "grunfeld",
  "Grünfeld Defense",
  "D80",
  "d4 Nf6 c4 g6 Nc3 d5",
  "Indian defenses"
 ],
 [
  "queens-indian",
  "Queen's Indian Defense",
  "E12",
  "d4 Nf6 c4 e6 Nf3 b6",
  "Indian defenses"
 ],
 [
  "catalan",
  "Catalan Opening",
  "E00",
  "d4 Nf6 c4 e6 g3",
  "Indian defenses"
 ],
 [
  "benoni",
  "Modern Benoni",
  "A60",
  "d4 Nf6 c4 c5 d5 e6",
  "Indian defenses"
 ],
 [
  "dutch",
  "Dutch Defense",
  "A80",
  "d4 f5",
  "Other systems"
 ],
 [
  "english",
  "English Opening",
  "A10",
  "c4",
  "Other systems"
 ],
 [
  "reti",
  "Réti Opening",
  "A09",
  "Nf3 d5 c4",
  "Other systems"
 ],
 [
  "kings-indian-attack",
  "King's Indian Attack",
  "A07",
  "Nf3 d5 g3",
  "Other systems"
 ]
].map(([id,name,eco,san,group])=>{const g=new Chess(),path=san.split(" ").map(s=>{const m=g.move(s,{strict:true});return m.from+m.to+(m.promotion||"")});return Object.freeze({id,name,eco,san,group,path:Object.freeze(path),fen:g.fen()})});
export function opening(id){return OPENINGS.find(r=>r.id===id)||null}
export function rootPath(id){return id==="start"?[]:[...(opening(id)||opening("pilot")).path]}
export function rootId(path){return OPENINGS.find(r=>r.path.length===path.length&&r.path.every((u,i)=>u===path[i]))?.id||"start"}
export function rootLabel(id){const r=opening(id);return r?r.name+" · "+r.eco:"Starting position"}
