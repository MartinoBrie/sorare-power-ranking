import { sorare } from "../serveur/functions/_commun/outils.ts";
const r = await sorare(`query($s:String!){user(slug:$s){l:boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:20){nodes{... on TaskLineup{aasmState score taskAppearances{index captain position score brut:score(withBonus:false) game{date statusTyped} playerGameScore{score scoreStatus}}}}}}}`, { s: "martinobrie" });
for (const n of r.user.l.nodes) { console.log("RES", n.aasmState, n.score); for (const a of n.taskAppearances) console.log("RES   ", JSON.stringify(a)); }
Deno.exit(0);
