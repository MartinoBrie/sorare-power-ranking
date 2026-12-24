import { enCours, enSaison } from "../serveur/functions/_commun/outils.ts";
const cle = Deno.env.get("SORARE_API_KEY")!;
const T = "so5LeaderboardContenders{nodes{so5Leaderboard{slug} so5Lineup{id draft cancelledAt bonuses{key bonusBasisPoints} so5Rankings{ranking score} so5Appearances{index captain position status score brut:score(withBonus:false) anyCard{slug} anyPlayerGameStats{anyGame{date statusTyped}}}}}}";
for (const [e, n] of [["opened", 3], ["opened", 6], ["closed", 3], ["closed", 6]]) { const r = await fetch("https://api.sorare.com/graphql", { method: "POST", headers: { "content-type": "application/json", APIKEY: cle }, body: JSON.stringify({ query: `query($s:String!){so5{so5Fixtures(sport:FOOTBALL,first:${n},aasmStates:["${e}"]){nodes{gameWeek endDate userFixtureResults(userSlug:$s){${T}}}}}}`, variables: { s: "martinobrie" } }) }); const t = await r.text(); console.log("RES", e, n, r.status, t.length, /"errors"/.test(t) ? t.slice(t.indexOf('"errors"'), t.indexOf('"errors"') + 400) : "ok"); }
const p: Record<string, any> = {}; await enSaison("martinobrie", p, '["closed"]', 3);
const L = Object.values(p); console.log("RES terminées", L.length);
for (const e of L.slice(0, 3)) console.log("RES ", e.m, e.l, e.r, e.g, JSON.stringify(e.b), e.rg != null, JSON.stringify(e.j.map((j: any) => [j.o, typeof j.c, j.k, j.d?.slice(0, 10), j.e, +(j.s / (j.b || 1)).toFixed(3)])));
Deno.exit(0);
