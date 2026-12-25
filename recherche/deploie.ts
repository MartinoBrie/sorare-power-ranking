import { enCours } from "../serveur/functions/_commun/outils.ts";
const r = await enCours("martinobrie", "foot"); console.log("RES en cours", r.eq.length, "bloquées", r.an.length, "annulées", JSON.stringify(r.ann.map((e: any) => [e.l, e.T, e.x, e.j.map((j: any) => [j.o.slice(0, 3), j.k, j.d, j.e, j.s > 0])])));
const n = await enCours("martinobrie", "nba"); console.log("RES nba", n.eq.length, n.ann.length);
Deno.exit(0);
