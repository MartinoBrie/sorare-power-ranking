// Surveillance, appelée par la base toutes les cinq minutes : absents, compositions de départ, envoi des notifications
import { enCours, rep, sb, sorare } from "../_commun/outils.ts";
import { envoie, type Appareil } from "../_commun/pousse.ts";
import { alertes, type Compo, type Equipe, equipesPro, equipesSite, type Fiche, type Joueur, match } from "../_commun/regles.ts";
const MIN = 6e4;
// deno-lint-ignore no-explicit-any
type X = any;
const JEU = "anyGame{id date}", QJ = `query($c:[String!]!){anyCards(slugs:$c){slug anyPlayer{slug displayName activeClub{slug} activeInjuries{status expectedEndDate} activeSuspensions{endDate} anyFutureGameStats(first:4){... on PlayerGameStats{${JEU}} ... on PlayerGameStatsBasketball{${JEU}}}}}}`;
const QC = "query($i:ID!){anyGame(id:$i){... on Game{homeTeam{slug} awayTeam{slug} homeFormation{startingLineup{slug} bench{slug}} awayFormation{startingLineup{slug} bench{slug}}}}}";
async function joueurs(C: string[]) {
  const P = new Map<string, Joueur>();
  for (let i = 0; i < C.length; i += 25) for (const c of (await sorare(QJ, { c: C.slice(i, i + 25) })).anyCards as X[]) {
    const p = c.anyPlayer; if (p) P.set(c.slug, { s: p.slug, n: p.displayName, club: p.activeClub?.slug ?? null, inj: (p.activeInjuries ?? []).map((x: X) => ({ status: x.status, fin: x.expectedEndDate })), sus: (p.activeSuspensions ?? []).map((x: X) => x.endDate), G: (p.anyFutureGameStats ?? []).filter((x: X) => x?.anyGame?.date).map((x: X) => ({ id: x.anyGame.id, d: x.anyGame.date })).sort((a: X, b: X) => a.d < b.d ? -1 : 1) });
  }
  return P;
}
async function compo(id: string): Promise<Compo | null> {
  const { data } = await sb.from("veille").select("valeur").eq("cle", "compo:" + id).maybeSingle(); if (data) return data.valeur as Compo;
  const g = (await sorare(QC, { i: id })).anyGame as X, S = (x: X) => (x ?? []).flat(3).map((y: X) => y.slug); if (!g?.homeTeam) return null;
  const c = { hs: g.homeTeam.slug, as: g.awayTeam?.slug, h: S(g.homeFormation?.startingLineup), hb: S(g.homeFormation?.bench), a: S(g.awayFormation?.startingLineup), ab: S(g.awayFormation?.bench) };
  if (c.h.length < 10 && c.a.length < 10) return null;
  if (c.h.length >= 10 && c.a.length >= 10 && c.hb.length && c.ab.length) await sb.from("veille").upsert({ cle: "compo:" + id, valeur: c, maj: new Date().toISOString() });
  return c;
}
async function passe() {
  const t = Date.now(), { data: U } = await sb.from("profils").select("id,sorare_slug,notifs").eq("statut", "actif").not("sorare_slug", "is", null).limit(30);
  const ids = (U ?? []).map((u) => u.id), [{ data: K }, { data: V }] = await Promise.all([sb.from("compos").select("id,donnees").in("id", ids), sb.from("veille").select().in("cle", ["nba", ...ids.map((i) => "eq:" + i)])]);
  const etat = new Map((V ?? []).map((v) => [v.cle, v])), E = new Map<string, Equipe[]>();
  await Promise.all((U ?? []).map(async (u) => {
    const v = etat.get("eq:" + u.id); let pro = (v?.valeur ?? []) as Equipe[];
    if (!v || t - Date.parse(v.maj) > 28 * MIN) try { const lu = await enCours(u.sorare_slug, "foot"); if (lu.lent) throw "Sorare trop lent"; pro = equipesPro(lu.eq); await sb.from("veille").upsert({ cle: "eq:" + u.id, valeur: pro, maj: new Date(t).toISOString() }); } catch (e) { console.error("équipes illisibles", String(e).slice(0, 150)); }
    E.set(u.id, [...pro, ...equipesSite((K ?? []).find((k) => k.id === u.id)?.donnees?.teams, u.sorare_slug, t)]);
  }));
  const L = [...E.values()].flat(), P = await joueurs([...new Set(L.flatMap((e) => e.L.map((x) => x.c)))]);
  const G = new Set<string>(); for (const e of L) if (e.sp === "foot") for (const x of e.L) { const p = P.get(x.c), g = p && match(p, x.d, t); if (g && Date.parse(g.d) - t < 90 * MIN) G.add(g.id); }
  const C = new Map(await Promise.all([...G].slice(0, 40).map(async (id) => [id, await compo(id).catch((e) => { console.error("compo illisible", String(e).slice(0, 150)); return null; })] as [string, Compo | null])));
  const f = etat.get("nba"), F = (f && t - Date.parse(f.maj) < 6 * 36e5 ? f.valeur : {}) as Record<string, Fiche>; let neuves = 0;
  for (const u of U ?? []) {
    const A = alertes(E.get(u.id) ?? [], P, C, F, t).filter((a) => a.type === "inc" ? u.notifs?.inc === true : u.notifs?.[a.type] !== false); if (!A.length) continue;
    const { data, error } = await sb.from("alertes").upsert(A.map((a) => ({ ...a, proprio: u.id })), { onConflict: "proprio,cle", ignoreDuplicates: true }).select("id"); if (error) console.error("alertes", error.message); neuves += data?.length ?? 0;
  }
  return { comptes: ids.length, equipes: L.length, joueurs: P.size, matchs: G.size, compos: [...C.values()].filter(Boolean).length, neuves, envoyees: await pousse(U ?? [], t), ms: Date.now() - t };
}
async function pousse(U: X[], t: number) {
  const { data: A } = await sb.from("alertes").select().is("pousse", null).gt("cree_le", new Date(t - 90 * MIN).toISOString()).order("id"); if (!A?.length) return 0;
  // la place est prise avant l'envoi : deux passages en même temps n'envoient pas deux fois
  const { data: pris } = await sb.from("alertes").update({ pousse: new Date().toISOString() }).in("id", A.map((a) => a.id)).is("pousse", null).select("id"), ok = new Set((pris ?? []).map((x) => x.id));
  const { data: D } = await sb.from("appareils").select(), h = +new Date().toLocaleString("en-GB", { timeZone: "Europe/Paris", hour: "2-digit", hour12: false }) % 24; let n = 0;
  for (const u of U) {
    const L = A.filter((a) => a.proprio === u.id && ok.has(a.id) && !a.lu && u.notifs?.[a.type] !== false), T = (D ?? []).filter((d) => d.proprio === u.id) as Appareil[]; if (!L.length || !T.length || (u.notifs?.nuit === true && h < 8)) continue;
    const { count } = await sb.from("alertes").select("id", { count: "exact", head: true }).eq("proprio", u.id).eq("lu", false);
    if (L.length <= 3) for (const a of L) n += await envoie(T, { titre: a.titre, texte: a.texte, lieu: a.lieu, n: count ?? 0 });
    else n += await envoie(T, { titre: `${L.length} alertes pour tes équipes`, texte: L.slice(0, 5).map((a) => a.titre).join(", ") + (L.length > 5 ? "…" : "."), lieu: "", n: count ?? 0 });
  }
  return n;
}
Deno.serve(async (req) => {
  const { data: k } = await sb.from("reglages").select("valeur").eq("cle", "cle_veille").single();
  if (!k?.valeur || req.headers.get("x-veille") !== k.valeur) return rep({ erreur: "Accès refusé." }, 401);
  try { return rep(await passe()); } catch (e) { console.error(e); return rep({ erreur: String(e).slice(0, 200) }, 500); }
});
