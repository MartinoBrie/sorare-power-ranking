// Règles des alertes, sans aucun accès au réseau : testables seules
export type Carte = { c: string; d: string | null };           // carte et date du match visé (null : prochain match)
export type Equipe = { nom: string; sp: "foot" | "nba"; lieu: string; L: Carte[] };
export type Joueur = { s: string; n: string; club: string | null; inj: { status: string | null; fin: string | null }[]; sus: (string | null)[]; G: { id: string; d: string }[] };
export type Compo = { hs: string; as: string; h: string[]; hb: string[]; a: string[]; ab: string[] };
export type Alerte = { cle: string; type: string; titre: string; texte: string; lieu: string };
const NOMS: Record<string, string> = { "premier-league-gb-eng": "Premier League", "ligue-1-fr": "Ligue 1", "laliga-es": "LaLiga", "bundesliga-de": "Bundesliga" };
const H = 36e5;

// deno-lint-ignore no-explicit-any
export function equipesSite(teams: Record<string, any>, pseudo: string, t: number): Equipe[] {
  const R: Equipe[] = [];
  for (const [k, x] of Object.entries(teams ?? {})) {
    const [m, l, , i, p] = k.split("|"), sq = /^squad(\d{4}-\d\d-\d\d)$/.exec(l ?? "");
    if (p !== pseudo || (m !== "arcade" && m !== "nba") || !x) continue;   // les équipes Pro sont lues directement chez Sorare
    if (sq && Date.parse(sq[1]) + 48 * H < t) continue;
    const c = (Array.isArray(x.c) ? x.c : []).filter((y: unknown) => typeof y === "string");
    // deno-lint-ignore no-explicit-any
    const L: Carte[] = x.eng?.j ? x.eng.j.filter((j: any) => j?.c && j.e !== "played").map((j: any) => ({ c: j.c, d: j.d ?? null })) : sq || c.length === 5 ? c.map((y: string) => ({ c: y, d: null })) : [];
    if (L.length) R.push({ nom: `${sq ? "Squad " : ""}${m === "nba" ? "NBA" : "Arcade"}${sq ? "" : " " + (+i + 1)}`, sp: m === "nba" ? "nba" : "foot", lieu: m + "|" + (sq ? "squad" : "compos"), L });
  }
  return R;
}
// deno-lint-ignore no-explicit-any
export const equipesPro = (eq: any[]): Equipe[] => (eq ?? []).filter((e) => e.m === "pro" || e.m === "is").map((e) => ({ nom: `${e.m === "is" ? "In-Season" : "Streaks"} ${NOMS[e.l] ?? ""}`.trim(), sp: "foot" as const, lieu: "pro|compos", L: (e.j ?? []).filter((j: any) => j?.c && j.e !== "played").map((j: any) => ({ c: j.c, d: j.d ?? null })) })).filter((e) => e.L.length);

export const match = (p: Joueur, d: string | null, t: number) => { const G = p.G.filter((g) => Date.parse(g.d) > t); if (!d) return G[0]; const x = Date.parse(d); return x <= t ? undefined : G.find((g) => Date.parse(g.d) === x) ?? G.find((g) => Math.abs(Date.parse(g.d) - x) < 36 * H); };
export const heure = (d: string) => new Date(d).toLocaleTimeString("fr-FR", { timeZone: "Europe/Paris", hour: "numeric", minute: "2-digit" }).replace(":", " h ").replace(" h 00", " h");
const HORS = new Set(["OUT", "DOUBTFUL", "OFS"]);

// fiche NBA laissée par le calcul du site : [match, forfait, incertain, statut Sorare à ce moment-là]
export type Fiche = [string, 0 | 1, 0 | 1, string | null];
export function etat(p: Joueur, sp: "foot" | "nba", g: { id: string; d: string }, t: number, compo?: Compo | null, f?: Fiche | null): { type: string; quoi: string } | null {
  const dans = Date.parse(g.d) - t;
  if (sp === "nba") {
    if (dans > 14 * H) return null;
    const s = p.inj.find((i) => HORS.has((i.status ?? "").toUpperCase()) && (!i.fin || i.fin > g.d));
    if (f && f[0] === g.id) {
      if (f[1]) return { type: "abs", quoi: "est forfait" };
      if (s && !HORS.has(f[3] ?? "")) return { type: "abs", quoi: "est annoncé forfait" };   // plus récent que le dernier calcul
      return f[2] ? { type: "inc", quoi: "est incertain" } : null;
    }
    return s ? { type: "abs", quoi: "est annoncé forfait" } : null;
  }
  // la composition officielle passe avant tout
  if (compo) {
    const dom = compo.h.includes(p.s) || compo.hb.includes(p.s) || (p.club === compo.hs && !compo.a.includes(p.s) && !compo.ab.includes(p.s)), ext = !dom && (compo.a.includes(p.s) || compo.ab.includes(p.s) || p.club === compo.as), T = dom ? compo.h : compo.a, B = dom ? compo.hb : compo.ab;
    if ((dom || ext) && T.length >= 10) return T.includes(p.s) ? null : B.includes(p.s) ? { type: "banc", quoi: "est sur le banc" } : B.length >= 5 ? { type: "abs", quoi: "n’est pas dans le groupe" } : { type: "banc", quoi: "n’est pas titulaire" };
  }
  if (dans > 24 * H) return null;
  if (p.sus.some((x) => !x || x > g.d)) return { type: "abs", quoi: "est suspendu" };
  if (p.inj.some((i) => !i.fin || i.fin > g.d)) return { type: "abs", quoi: "est blessé" };
  return null;
}
export function alertes(E: Equipe[], P: Map<string, Joueur>, C: Map<string, Compo | null>, F: Record<string, Fiche>, t: number): Alerte[] {
  const M = new Map<string, Alerte & { E: Set<string> }>();
  for (const e of E) for (const { c, d } of e.L) {
    const p = P.get(c), g = p && match(p, d, t); if (!p || !g) continue;
    const z = etat(p, e.sp, g, t, C.get(g.id), F[p.s]); if (!z) continue;
    const cle = `${z.type}|${p.s}|${g.id}`, a = M.get(cle) ?? { cle, type: z.type, titre: `${p.n} ${z.quoi}`, texte: heure(g.d), lieu: e.lieu, E: new Set<string>() }; a.E.add(e.nom); M.set(cle, a);
  }
  return [...M.values()].map(({ E, texte, ...a }) => ({ ...a, texte: `Match à ${texte}. Équipe${E.size > 1 ? "s" : ""} : ${[...E].join(", ")}.` }));
}
