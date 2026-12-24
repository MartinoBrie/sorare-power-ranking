import { enCours, rangeIS, sorare, EQ_IS } from "../serveur/functions/_commun/outils.ts";
const r = await enCours("martinobrie", "foot"); console.log("RES en cours", JSON.stringify(r.eq.map((e: any) => [e.m, e.l, e.T, e.g])));
const F = (await sorare(`{so5{so5Fixtures(sport:FOOTBALL,first:40,aasmStates:["closed"]){nodes{slug gameWeek}}}}`, {})).so5.so5Fixtures.nodes;
const p: Record<string, any> = {}; for (const f of F) rangeIS([(await sorare(`query($s:String!,$f:String!){so5{so5Fixture(slug:$f){${EQ_IS}}}}`, { s: "martinobrie", f: f.slug })).so5.so5Fixture], p);
const L = Object.values(p); console.log("RES terminées", L.length);
for (const e of L.slice(0, 3)) console.log("RES ", e.m, e.l, e.r, JSON.stringify(e.b), e.rg != null, JSON.stringify(e.j.map((j: any) => [j.o, typeof j.c, j.k, j.e, +(j.s / (j.b || 1)).toFixed(3)])));
// bonus de rareté des classements Rare : rapports seulement, sans nom
for (const q of ["limited", "rare"]) for (const f of F.slice(0, 14)) for (const k of ["england", "spain", "france", "germany"]) try { const n = (await sorare(`query($s:String!){so5{so5Leaderboard(slug:$s){so5Rankings(first:2){nodes{so5Lineup{bonuses{bonusBasisPoints} so5Appearances{captain score brut:score(withBonus:false) anyCard{power}}}}}}}}`, { s: `${f.slug}-seasonal-${k}-in_season_${k}_${q}` })).so5.so5Leaderboard.so5Rankings.nodes; const D = n.flatMap((x: any) => { const b = x.so5Lineup.bonuses.reduce((s: number, y: any) => s + y.bonusBasisPoints, 0) / 1e4; return x.so5Lineup.so5Appearances.filter((a: any) => a.brut > 5).map((a: any) => +(a.score / a.brut - a.anyCard.power - (a.captain ? .5 : 0) - b).toFixed(3)); }); if (D.length) console.log("RES reste", q, k, JSON.stringify(D)); break; } catch (_) { /* pas de classement */ }
Deno.exit(0);
