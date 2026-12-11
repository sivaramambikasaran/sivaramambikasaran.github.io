/* KPK curation v1: every current root where the defending king can legally capture
 * the sole pawn immediately. Verified against the exact local rules in CI.
 * The original corpus, reference PGNs and progress IDs remain immutable. */
(function(root){
 const warmups=new Set(["KPK-12579","KPK-143777","KPK-15619","KPK-21253","KPK-22151","KPK-277569","KPK-277713","KPK-27785","KPK-27929","KPK-77203","KPK-78101","KPK-10883","KPK-144675","KPK-217141"]);
 const isWarmup=id=>warmups.has(typeof id==="string"?id:id.id);
 root.ChessLabKpkCuration=Object.freeze({isWarmup,active:rows=>rows.filter(x=>!isWarmup(x)),warmups:rows=>rows.filter(isWarmup)});
})(globalThis);
