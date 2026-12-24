import { enCours, enSaison } from "../serveur/functions/_commun/outils.ts";
const r = await enCours("martinobrie", "foot"); console.log("RES en cours", r.eq.map((e: any) => [e.m, e.l, e.T, e.g]));
// forme vérifiée sur des gameweeks terminées, sans afficher les joueurs
const p: Record<string, any> = {}; await enSaison("martinobrie", p, '["closed"]', 20);
const L = Object.values(p); console.log("RES terminées", L.length);
for (const e of L.slice(0, 3)) console.log("RES ", e.m, e.l, e.r, e.g, JSON.stringify(e.b), e.rg != null, JSON.stringify(e.j.map((j: any) => [j.o, typeof j.c, j.k, j.d?.slice(0, 10), j.e, +(j.s / (j.b || 1)).toFixed(3)])));
Deno.exit(0);
