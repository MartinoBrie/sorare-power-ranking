import { createClient } from "npm:@supabase/supabase-js@2.121.0";
export const SITE = "https://martinobrie.github.io";
export const DEPOT = "MartinoBrie/sorare-power-ranking";
export const env = (k: string) => (Deno.env.get(k) ?? "").trim();
export const sb = createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"), { auth: { persistSession: false } });
export const CORS = { "Access-Control-Allow-Origin": SITE, "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info", "Access-Control-Allow-Methods": "POST, OPTIONS", "Vary": "Origin" };
export const rep = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status, headers: { ...CORS, "Content-Type": "application/json" } });
export class Refus extends Error { constructor(m: string, public code = 400) { super(m); } }
export const dort = (n: number) => new Promise((f) => setTimeout(f, n));

export async function sorare(q: string, variables: Record<string, unknown>, jeton?: string) {
  for (let essai = 0; essai < 5; essai++) {
    const r = await fetch("https://api.sorare.com/graphql", { method: "POST", headers: { "content-type": "application/json", ...(jeton ? { Authorization: "Bearer " + jeton } : { APIKEY: env("SORARE_API_KEY") }) }, body: JSON.stringify({ query: q, variables }) });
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
  const reg = await sorare(`{config{exchangeRate{rates}} cardSet{currentSet(sport:${S}){slug name endDate}}}`, {});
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
const PAS = "steps{level target state}", EQ = "nodes{... on TaskLineup{id aasmState score step{target} board{... on CareerBoard{so5Competition{slug}}} taskAppearances{captain position score brut:score(withBonus:false) card{slug} game{date statusTyped}}}}";
// deno-lint-ignore no-explicit-any
export async function enCours(slug: string, sport: "foot" | "nba"): Promise<any> {
  const S = sport === "nba" ? "NBA" : "FOOTBALL", pro = sport === "foot";
  const u = (await sorare(`query($s:String!){user(slug:$s){setBoard(sport:${S},mode:CAREER){${PAS}} c:boardsLineups(sport:${S},mode:CAREER,rarity:common,first:20){${EQ}}${pro ? ` boards(sport:${S},mode:CAREER,rarities:[limited]){... on CareerBoard{so5Competition{slug} ${PAS}}} l:boardsLineups(sport:${S},mode:CAREER,rarity:limited,first:20){${EQ}}` : ""}}}`, { s: slug })).user;
  if (!u) throw new Refus("Sorare ne trouve pas ton compte.");
  // deno-lint-ignore no-explicit-any
  const pas = (b: any) => (b?.steps ?? []).map((x: any) => [x.target, x.state]), eq: Record<string, any> = {}, finies: unknown[] = [];
  for (const [mode, L] of [[pro ? "arcade" : "nba", u.c?.nodes], ["pro", u.l?.nodes]] as const) for (const x of L ?? []) {
    const lg = mode === "pro" ? LIGUES[x?.board?.so5Competition?.slug] : ""; if (!x?.id || lg === undefined || eq[x.id]) continue;
    // en Pro, une carte jouée à un palier reste bloquée tant que ce palier est en cours
    // deno-lint-ignore no-explicit-any
    if (x.aasmState !== "READY") { if (mode === "pro") finies.push({ l: lg, T: x.step?.target ?? null, e: x.aasmState, c: (x.taskAppearances ?? []).map((a: any) => a.card?.slug).filter(Boolean) }); continue; }
    // deno-lint-ignore no-explicit-any
    eq[x.id] = { id: x.id, m: mode, l: lg, T: x.step?.target ?? null, s: x.score ?? 0, j: (x.taskAppearances ?? []).map((a: any) => ({ c: a.card?.slug, o: a.position, k: !!a.captain, s: a.score ?? 0, b: a.brut ?? 0, d: a.game?.date, e: a.game?.statusTyped })) };
  }
  // deno-lint-ignore no-explicit-any
  return { set: pas(u.setBoard), pro: Object.fromEntries((u.boards ?? []).flatMap((b: any) => LIGUES[b?.so5Competition?.slug] ? [[LIGUES[b.so5Competition.slug], pas(b)]] : [])), eq: Object.values(eq), finies, le: Date.now() };
}
