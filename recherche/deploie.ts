import { enCours } from "../serveur/functions/_commun/outils.ts";
for (const s of ["foot", "nba"] as const) { const r = await enCours("martinobrie", s); console.log("RES", s, JSON.stringify({ ...r, eq: r.eq.map((e: any) => ({ ...e, id: "…", j: e.j.map((j: any) => ({ ...j, c: typeof j.c })) })) })); }
Deno.exit(0);
