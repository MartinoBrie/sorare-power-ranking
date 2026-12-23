// Retour de la connexion Sorare : on note quel compte Sorare a dit oui, puis on oublie son jeton
import { env, sb, SITE, sorare } from "../_commun/outils.ts";
Deno.serve(async (req) => {
  const u = new URL(req.url), code = u.searchParams.get("code"), etat = u.searchParams.get("state") ?? "";
  const { data: e } = await sb.from("oauth_etats").delete().eq("etat", etat).select().maybeSingle();
  const va = (r: string) => Response.redirect((e?.retour ?? SITE + "/sorare-power-ranking/") + "#sorare-" + r, 302);
  if (!e || Date.now() - +new Date(e.cree_le) > 9e5) return va("expire");
  if (!code) return va("refus");
  try {
    const r = await fetch("https://api.sorare.com/oauth/token", { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ client_id: env("SORARE_CLIENT_ID"), client_secret: env("SORARE_CLIENT_SECRET"), code, grant_type: "authorization_code", redirect_uri: env("SUPABASE_URL") + "/functions/v1/sorare-retour" }) });
    const t = await r.json().catch(() => null);
    if (!r.ok || !t?.access_token) { console.error("jeton", r.status, t?.error, t?.error_description); return va("erreur"); }
    const m = (await sorare("{currentUser{slug nickname}}", {}, t.access_token)).currentUser;
    if (!m?.slug) return va("erreur");
    const { data: avant } = await sb.from("profils").select("sorare_slug").eq("id", e.id).maybeSingle();
    const { error } = await sb.from("profils").update({ sorare_slug: m.slug, sorare_nom: m.nickname, synchro_foot: null, synchro_nba: null }).eq("id", e.id).eq("statut", "actif");
    if (error) { console.error(error); return va(error.code === "23505" ? "pris" : "erreur"); }
    if (avant?.sorare_slug && avant.sorare_slug !== m.slug) { const F = ["foot", "nba"].map((s) => `galeries/${e.id}-${s}.gz`); await sb.storage.from("donnees").remove(F); await sb.from("fichiers").delete().in("nom", F); }
    return va("ok");
  } catch (x) { console.error(x); return va("erreur"); }
});
