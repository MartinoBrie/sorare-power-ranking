import { enCours, sorare } from "../serveur/functions/_commun/outils.ts";
const r = await enCours("martinobrie", "nba"); console.log("RES nba en cours", r.eq.length, JSON.stringify(r.eq.map((e: any) => [e.id.slice(-6), e.T, e.j.map((j: any) => [j.d, j.e, !!j.c, j.s > 0])])), new Date().toISOString());
const u = (await sorare(`{user(slug:"martinobrie"){boardsLineups(sport:NBA,mode:CAREER,rarity:common,first:6){nodes{... on TaskLineup{id aasmState cancelledAt step{target} taskAppearances{game{date statusTyped}}}}}}}`, {})).user.boardsLineups.nodes;
for (const x of u) console.log("RES ", x.id.slice(-6), x.aasmState, x.step?.target, x.cancelledAt, JSON.stringify(x.taskAppearances.map((a: any) => [a.game?.date?.slice(5, 16), a.game?.statusTyped])));
const f = await enCours("martinobrie", "foot"); console.log("RES foot", JSON.stringify([...f.eq, ...f.ann].map((e: any) => [e.m, e.l, !!e.x, e.j.map((j: any) => [j.d?.slice(5, 16), j.e])])));
Deno.exit(0);
