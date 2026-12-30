import { enCours, scores } from "../serveur/functions/_commun/outils.ts";
for (const lim of [9000, 40000]) {
  const t = Date.now(), r = await enCours("martinobrie", "foot", lim), E = r.eq.filter((e: any) => e.m === "pro");
  console.log("RES limite", lim, "ms", Date.now() - t, "lent", !!r.lent, "streaks", E.length, "in-season", r.eq.filter((e: any) => e.m === "is").length, "paliers", Object.keys(r.pro).length);
  if (E.length) { const u = Date.now(), s = await scores("foot", E.map((e: any) => ({ id: e.id, pro: 1, j: e.j.map((j: any) => ({ c: j.c, o: j.o, d: j.d })) }))); let ok = 0, n = 0; for (const e of E) e.j.forEach((j: any, i: number) => { n++; const g: any = s[e.id][i]; if (g && Math.abs(g.b - j.b) < .05 && Date.parse(g.d) === Date.parse(j.d)) ok++; else console.log("RES écart", j.e, g?.e, j.d, g?.d, j.b, g?.b); }); console.log("RES scores directs", ok, "/", n, "ms", Date.now() - u); }
}
