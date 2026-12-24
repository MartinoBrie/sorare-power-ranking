import { enCours } from "../serveur/functions/_commun/outils.ts";
for (const s of ["foot", "nba"] as const) { const r = await enCours("martinobrie", s); console.log("RES", s, "en cours", r.eq.map((e: any) => [e.m, e.l, e.T]), "terminées", JSON.stringify(r.finies.map((f: any) => [f.l, f.T, f.e, f.c.length]))); }
Deno.exit(0);
