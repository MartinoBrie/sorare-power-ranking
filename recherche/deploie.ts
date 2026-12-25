import { enCours } from "../serveur/functions/_commun/outils.ts";
const r = await enCours("martinobrie", "foot"); console.log("RES en cours", r.eq.length, "| cartes bloquées", r.an.length, JSON.stringify(r.an.map((a: any) => [a.d, a.e])), "les trois citées", ["ouattara", "hecke", "dewsbury"].map((n) => r.an.some((a: any) => a.c.includes(n))), "raya, odegaard", ["raya", "degaard"].map((n) => r.an.some((a: any) => a.c.includes(n))));
const n = await enCours("martinobrie", "nba"); console.log("RES nba", n.eq.length, n.an.length);
Deno.exit(0);
