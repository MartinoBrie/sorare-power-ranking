import { enCours, enSaison } from "../serveur/functions/_commun/outils.ts";
const p: Record<string, any> = {}; await enSaison("martinobrie", p); const L = Object.values(p); console.log("RES in-season", L.length);
for (const e of L) console.log("RES ", e.l, e.r, e.g, e.fin, JSON.stringify(e.b), e.rg, JSON.stringify(e.j.map((j: any) => [j.o?.slice(0, 3), !!j.c, j.k, j.d, j.e])));
const t = Date.now(), r = await enCours("martinobrie", "foot"); console.log("RES tout", r.eq.length, r.ann.length, Date.now() - t, "ms");
if (!L.length) Deno.exit(1); Deno.exit(0);
