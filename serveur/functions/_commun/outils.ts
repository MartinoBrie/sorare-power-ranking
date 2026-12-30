import { createClient } from "npm:@supabase/supabase-js@2.121.0";
export const SITE = "https://martinobrie.github.io";
export const DEPOT = "MartinoBrie/sorare-power-ranking";
export const env = (k: string) => (Deno.env.get(k) ?? "").trim();
export const sb = createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"), { auth: { persistSession: false } });
export const CORS = { "Access-Control-Allow-Origin": SITE, "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info", "Access-Control-Allow-Methods": "POST, OPTIONS", "Vary": "Origin" };
export const rep = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status, headers: { ...CORS, "Content-Type": "application/json" } });
export class Refus extends Error { constructor(m: string, public code = 400) { super(m); } }
export const dort = (n: number) => new Promise((f) => setTimeout(f, n));

export async function sorare(q: string, variables: Record<string, unknown>, jeton?: string, limite = 0, essais = 5) {
  for (let essai = 0; essai < essais; essai++) {
    const r = await fetch("https://api.sorare.com/graphql", { method: "POST", headers: { "content-type": "application/json", ...(jeton ? { Authorization: "Bearer " + jeton } : { APIKEY: env("SORARE_API_KEY") }) }, body: JSON.stringify({ query: q, variables }), ...(limite ? { signal: AbortSignal.timeout(limite) } : {}) });
    if (r.status === 429 || r.status >= 500) { await r.body?.cancel(); await dort(Math.min(20000, 1000 * Math.max(+(r.headers.get("retry-after") ?? 0), 2 * (essai + 1)))); continue; }
    const d = await r.json().catch(() => null);
    if (!r.ok || !d?.data) { console.error("sorare", r.status, JSON.stringify(d?.errors ?? null).slice(0, 300)); throw new Refus("Sorare a refusé la demande. Réessaie dans quelques minutes.", 502); }
    return d.data;
  }
  throw new Refus("Sorare est très sollicité. Réessaie dans quelques minutes.", 503);
}

const PRIX = "liveSingleSaleOffer{receiverSide{amounts{eurCents usdCents gbpCents wei lamport}}}";
const Q = `query($slug:String!,$after:String,$sport:Sport,$r:[Rarity!]){user(slug:$slug){cards(first:50,after:$after,sport:$sport,rarities:$r){pageInfo{hasNextPage endCursor} nodes{slug rarityTyped inSeasonEligible seasonYear serialNumber power grade pictureUrl cardSet{slug} skinEdition{skinName variantName bonus} anyPositions anyPlayer{slug} ${PRIX}}}}}`;
// même forme que la collecte de la nuit (sorare_collecte.py, fonction carte)
// deno-lint-ignore no-explicit-any
function carte(c: any, taux: Record<string, number>) {
  const m = c.liveSingleSaleOffer?.receiverSide?.amounts ?? {}, e = taux.eur, v = m.eurCents ? m.eurCents / 100 : !e ? 0 : m.wei ? Number(m.wei) / 1e18 * e : m.usdCents && taux.usd ? m.usdCents / 100 / taux.usd * e : m.gbpCents && taux.gbp ? m.gbpCents / 100 / taux.gbp * e : m.lamport && taux.sol ? Number(m.lamport) / 1e9 / taux.sol * e : 0;
  const ask = Math.round(v * 100) / 100 || null;
  const k: Record<string, unknown> = { id: c.slug, p: c.anyPlayer.slug, r: c.rarityTyped, in: c.inSeasonEligible, yr: c.seasonYear, sn: c.serialNumber, pow: Number(c.power ?? 1), gr: c.grade, pos: c.anyPositions, ask, im: c.pictureUrl?.startsWith("https://assets.sorare.com/") ? c.pictureUrl.slice(26) : null };
  if (k.r === "common") { const e = c.skinEdition ?? {}; k.pow = Number(e.bonus ?? 1); k.ed = [e.skinName ?? "Standard", e.variantName].filter(Boolean).join(" "); }
  return k;
}
export async function gzip(t: string) { return new Uint8Array(await new Response(new Blob([t]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer()); }

export async function galerie(id: string, slug: string, sport: "foot" | "nba") {
  const S = sport === "nba" ? "NBA" : "FOOTBALL";
  const reg = await sorare(`{config{exchangeRate{rates}} cardSet{currentSet(sport:${S}){slug name}}}`, {});
  const set = reg.cardSet.currentSet?.slug, taux = reg.config.exchangeRate.rates.eth ?? {}, L: unknown[] = [];
  let after: string | null = null, n = 0;
  do {
    const p = (await sorare(Q, { slug, after, sport: S, r: sport === "nba" ? ["common"] : ["common", "limited", "rare", "super_rare", "unique", "custom_series"] })).user.cards;
    for (const c of p.nodes) if (c.rarityTyped !== "common" || (set && c.cardSet?.slug === set)) L.push(carte(c, taux));
    after = p.pageInfo.hasNextPage ? p.pageInfo.endCursor : null; n++;
  } while (after && n < 400);
  const corps = await gzip(JSON.stringify({ pseudo: slug, cards: L, le: Date.now() })), nom = `galeries/${id}-${sport}.gz`;
  const { error } = await sb.storage.from("donnees").upload(nom, corps, { upsert: true, contentType: "application/octet-stream", cacheControl: "0" });
  if (error) { console.error(error); throw new Refus("Tes cartes n'ont pas pu être enregistrées.", 500); }
  await sb.from("fichiers").upsert({ nom, proprio: id, maj: new Date().toISOString(), octets: corps.length });
  return L.length;
}

// ---- Paliers et équipes en cours, lus au moment de l'appui. Rien n'est enregistré ici : la réponse va seulement à la personne connectée
const LIGUES: Record<string, string> = { "seasonal-england": "premier-league-gb-eng", "seasonal-france": "ligue-1-fr", "seasonal-spain": "laliga-es", "seasonal-germany": "bundesliga-de" };
const PAS = "steps{level target state}", EQ = "nodes{... on TaskLineup{id aasmState cancelledAt score step{target} board{... on CareerBoard{so5Competition{slug}}} taskAppearances{captain position score brut:score(withBonus:false) card{slug} game{date statusTyped}}}}";
// deno-lint-ignore no-explicit-any
// Les équipes Streaks sont lues à part : Sorare met parfois plus de 30 secondes à les donner. « lent » : pas eu de réponse dans le temps prévu
export async function enCours(slug: string, sport: "foot" | "nba", limite = 28000): Promise<any> {
  const S = sport === "nba" ? "NBA" : "FOOTBALL", pro = sport === "foot";
  const saison: Record<string, unknown> = {}, [r0, l0] = await Promise.all([sorare(`query($s:String!){user(slug:$s){setBoard(sport:${S},mode:CAREER){${PAS}} c:boardsLineups(sport:${S},mode:CAREER,rarity:common,first:20){${EQ}}${pro ? ` boards(sport:${S},mode:CAREER,rarities:[limited]){... on CareerBoard{so5Competition{slug} ${PAS}}}` : ""}}}`, { s: slug }),
    pro ? sorare(`query($s:String!){user(slug:$s){l:boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:20){${EQ}}}}`, { s: slug }, undefined, limite, 1).catch((e) => { console.error("streaks illisibles", String(e).slice(0, 120)); return null; }) : null, pro ? enSaison(slug, saison) : null]);
  const lent = pro && !l0?.user?.l, u = r0.user && { ...r0.user, l: l0?.user?.l };
  if (!u) throw new Refus("Sorare ne trouve pas ton compte.");
  // deno-lint-ignore no-explicit-any
  const pas = (b: any) => (b?.steps ?? []).map((x: any) => [x.target, x.state]), eq: Record<string, any> = {}, an: any[] = [], ann: any[] = [];
  // deno-lint-ignore no-explicit-any
  const J = (x: any) => (x.taskAppearances ?? []).map((a: any) => ({ c: a.card?.slug, o: a.position, k: !!a.captain, s: a.score ?? 0, b: a.brut ?? 0, d: a.game?.date, e: a.game?.statusTyped }));
  for (const [mode, L] of [[pro ? "arcade" : "nba", u.c?.nodes], ["pro", u.l?.nodes]] as const) for (const x of L ?? []) {
    const lg = mode === "pro" ? LIGUES[x?.board?.so5Competition?.slug] : ""; if (!x?.id || x.aasmState !== "READY" || lg === undefined || eq[x.id]) continue;
    // deno-lint-ignore no-explicit-any
    eq[x.id] = { id: x.id, m: mode, l: lg, T: x.step?.target ?? null, s: x.score ?? 0, j: J(x) };
  }
  // équipe Streaks annulée : ses cartes qui n'ont pas encore joué restent bloquées en Streaks jusqu'à la fin de leur match
  for (const x of u.l?.nodes ?? []) if (x?.aasmState === "CANCELLED") {
    const l = LIGUES[x.board?.so5Competition?.slug], j = J(x); if (l && j.some((y: any) => y.d && y.e !== "played")) ann.push({ id: x.id, m: "pro", l, T: x.step?.target ?? null, s: x.score ?? 0, x: x.cancelledAt ?? new Date().toISOString(), j });
    for (const a of x.taskAppearances ?? []) if (a.card?.slug && a.game?.date && a.game.statusTyped !== "played") an.push({ c: a.card.slug, d: a.game.date, e: a.game.statusTyped });
  }
  Object.assign(eq, saison);
  // deno-lint-ignore no-explicit-any
  return { set: pas(u.setBoard), pro: Object.fromEntries((u.boards ?? []).flatMap((b: any) => LIGUES[b?.so5Competition?.slug] ? [[LIGUES[b.so5Competition.slug], pas(b)]] : [])), eq: Object.values(eq), an, ann, le: Date.now(), ...(lent ? { lent } : {}) };
}

// Équipes In-Season (classements par gameweek) : ouvertes ou en cours. Une lecture ratée n'empêche pas de rendre les Streaks
const PAYS: Record<string, string> = { england: "premier-league-gb-eng", france: "ligue-1-fr", spain: "laliga-es", germany: "bundesliga-de" };
export const EQ_IS = "gameWeek endDate so5LineupsPaginated(userSlug:$s,first:20){nodes{id draft cancelledAt so5Leaderboard{slug} bonuses{key bonusBasisPoints} so5Rankings{ranking score} so5Appearances{index captain position status score brut:score(withBonus:false) anyCard{slug} anyPlayerGameStats{anyGame{date statusTyped}}}}}";
// deno-lint-ignore no-explicit-any
export function rangeIS(F: any[], eq: Record<string, any>) {
  for (const f of F) for (const x of f?.so5LineupsPaginated?.nodes ?? []) {   // visible avant la fermeture des inscriptions, contrairement aux résultats
    const m = /-in_season_(england|france|spain|germany)_(limited|rare)$/.exec(x?.so5Leaderboard?.slug ?? ""); if (!m || !x?.id || x.draft || x.cancelledAt) continue;
    // deno-lint-ignore no-explicit-any
    const A = [...(x.so5Appearances ?? [])].sort((a: any, b: any) => a.index - b.index).slice(0, 5);
    // deno-lint-ignore no-explicit-any
    eq[x.id] = { id: x.id, m: "is", l: PAYS[m[1]], r: m[2], T: null, g: f.gameWeek, fin: f.endDate, b: (x.bonuses ?? []).map((y: any) => [y.key, y.bonusBasisPoints]), rg: x.so5Rankings?.[0]?.ranking ?? null, s: x.so5Rankings?.[0]?.score ?? 0, j: A.map((a: any) => ({ c: a.anyCard?.slug, o: a.position, k: !!a.captain, s: a.score ?? 0, b: a.brut ?? 0, d: a.anyPlayerGameStats?.anyGame?.date ?? f.endDate, e: a.anyPlayerGameStats?.anyGame?.statusTyped ?? (a.status === "done" ? "played" : a.status) })) };
  }
}
// deno-lint-ignore no-explicit-any
export async function enSaison(slug: string, eq: Record<string, any>) {
  try { rangeIS((await sorare(`query($s:String!){so5{so5Fixtures(sport:FOOTBALL,first:5,aasmStates:["opened","started"]){nodes{${EQ_IS}}}}}`, { s: slug })).so5.so5Fixtures.nodes, eq); }
  catch (e) { console.error("in-season illisible", String(e).slice(0, 200)); }
}

// Équipes Arcade et NBA : Sorare n'en montre plus la composition. La page envoie les cartes de l'équipe, on lit seulement les scores publics des joueurs.
// d : date du match déjà connue ; sinon premier match à partir de « de ». b : score sans aucun bonus
const POSTES = new Set(["Goalkeeper", "Defender", "Midfielder", "Forward"]);
// deno-lint-ignore no-explicit-any
export async function scores(sport: "foot" | "nba", E: any[]) {
  const nb = sport === "nba", R: Record<string, unknown[]> = {}, L = E.slice(0, 16).flatMap((e: any) => (Array.isArray(e?.j) ? e.j : []).slice(0, 5).map((j: any, i: number) => ({ id: String(e.id).slice(0, 80), i, c: String(j?.c ?? "").slice(0, 160), o: String(j?.o ?? ""), d: Date.parse(j?.d) || 0, de: Number(e.de) || 0 })));
  // une demande par poste : Sorare note différemment un même joueur selon le poste de la carte
  await Promise.all([...new Set(L.map((x) => nb || !POSTES.has(x.o) ? "" : x.o))].map(async (o) => {
    const T = L.filter((x) => (nb || !POSTES.has(x.o) ? "" : x.o) === o);
    // deno-lint-ignore no-explicit-any
    const V = new Map<string, any>((await sorare(`query($c:[String!]!){anyCards(slugs:$c){slug anyPlayer{playerGameScores(last:6${o ? ",position:" + o : ""}){score anyGame{date statusTyped}} anyFutureGameStats(first:4){... on ${nb ? "PlayerGameStatsBasketball" : "PlayerGameStats"}{anyGame{date statusTyped}}}}}}`, { c: [...new Set(T.map((x) => x.c))] })).anyCards.map((c: any) => [c.slug, c.anyPlayer]));
    for (const x of T) {
      const p = V.get(x.c), M = new Map<number, { d: string; e: string; b: number }>();
      for (const g of p?.anyFutureGameStats ?? []) if (g?.anyGame?.date) M.set(Date.parse(g.anyGame.date), { d: g.anyGame.date, e: g.anyGame.statusTyped, b: 0 });
      for (const g of p?.playerGameScores ?? []) if (g?.anyGame?.date) M.set(Date.parse(g.anyGame.date), { d: g.anyGame.date, e: g.anyGame.statusTyped, b: g.score ?? 0 });
      const G = [...M].sort((a, b) => a[0] - b[0]), g = x.d ? M.get(x.d) ?? G.filter((y) => Math.abs(y[0] - x.d) < 36 * 36e5).sort((a, b) => Math.abs(a[0] - x.d) - Math.abs(b[0] - x.d))[0]?.[1] : G.find((y) => y[0] >= x.de)?.[1];
      (R[x.id] ??= [])[x.i] = g ?? null;
    }
  }));
  return R;
}
