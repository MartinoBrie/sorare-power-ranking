import { CORS, DEPOT, enCours, env, galerie, Refus, rep, sb, scores, SITE } from "../_commun/outils.ts";
import { CHOIX, envoie, serviceConnu } from "../_commun/pousse.ts";
const DELAI = 60 * 60e3, MODES: Record<string, [string, string]> = { prix: ["maj.yml", "prix"], matchs: ["maj.yml", "matchs"], complet: ["maj.yml", "complet"], nba: ["nba.yml", "nba"] };
const gh = (p: string, body?: unknown) => fetch(`https://api.github.com/repos/${DEPOT}/actions/${p}`, { method: body ? "POST" : "GET", headers: { Accept: "application/vnd.github+json", "User-Agent": "gameweek", Authorization: "Bearer " + env("GH_JETON") }, body: body ? JSON.stringify(body) : undefined });
Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
  try {
    const { data: { user } } = await sb.auth.getUser((req.headers.get("authorization") ?? "").replace(/^Bearer /i, ""));
    if (!user) throw new Refus("Reconnecte-toi.", 401);
    const { data: moi } = await sb.from("profils").select().eq("id", user.id).maybeSingle();
    if (!moi) throw new Refus("Compte introuvable.", 401);
    const { action, ...a } = await req.json().catch(() => ({}));
    if (moi.statut !== "actif") throw new Refus("Ton compte n'est pas encore validé.", 403);
    if (action === "lien") {
      const etat = crypto.randomUUID() + crypto.randomUUID(), retour = SITE + (a.page === "/sorare-power-ranking/test.html" ? a.page : "/sorare-power-ranking/");
      await sb.from("oauth_etats").delete().lt("cree_le", new Date(Date.now() - 36e5).toISOString()); await sb.from("oauth_etats").insert({ etat, id: moi.id, retour });
      return rep({ url: "https://sorare.com/oauth/authorize?" + new URLSearchParams({ client_id: env("SORARE_CLIENT_ID"), redirect_uri: env("SUPABASE_URL") + "/functions/v1/sorare-retour", response_type: "code", scope: "", state: etat }) });
    }
    if (action === "synchro") {
      const sport = a.sport === "nba" ? "nba" : "foot", col = "synchro_" + sport;
      if (!moi.sorare_slug) throw new Refus("Relie d'abord ton compte Sorare.");
      const avant = moi[col], reste = avant && moi.role !== "admin" ? DELAI - (Date.now() - +new Date(avant)) : 0;
      if (reste > 0) throw new Refus(`Cartes déjà actualisées il y a peu : une fois par heure au maximum. Réessaie dans ${Math.ceil(reste / 6e4)} min.`, 429);
      // la place est prise avant de commencer : deux demandes en même temps ne passent pas
      let q = sb.from("profils").update({ [col]: new Date().toISOString() }).eq("id", moi.id); q = avant ? q.eq(col, avant) : q.is(col, null);
      const { data: pris } = await q.select("id"); if (!pris?.length) throw new Refus("Une actualisation est déjà en cours.", 429);
      try { return rep({ cartes: await galerie(moi.id, moi.sorare_slug, sport) }); } catch (e) { await sb.from("profils").update({ [col]: avant }).eq("id", moi.id); throw e; }
    }
    if (action === "equipes") {
      if (!moi.sorare_slug) throw new Refus("Relie d'abord ton compte Sorare.");
      const sport = a.sport === "nba" ? "nba" : "foot", suivre = Array.isArray(a.suivi) && a.suivi.length;
      const [r, suivi] = await Promise.all([enCours(moi.sorare_slug, sport, a.connues ? 14000 : 40000), suivre ? scores(sport, a.suivi).catch((e) => { console.error("suivi illisible", String(e).slice(0, 200)); return null; }) : null]);
      return rep({ ...r, suivi });
    }
    // cloche et notifications
    if (action === "notifs") {
      if (a.prefs && typeof a.prefs === "object") { moi.notifs = Object.fromEntries(CHOIX.filter((k) => typeof a.prefs[k] === "boolean").map((k) => [k, a.prefs[k]])); await sb.from("profils").update({ notifs: moi.notifs }).eq("id", moi.id); }
      return rep({ cle: env("VAPID_PUBLIQUE"), prefs: moi.notifs ?? {} });
    }
    if (action === "abonne") {
      const s = a.sub ?? {}, u = String(s.endpoint ?? ""), p = String(s.keys?.p256dh ?? ""), k = String(s.keys?.auth ?? "");
      if (!serviceConnu(u) || u.length > 1000 || !/^[\w-]{80,100}$/.test(p) || !/^[\w-]{16,40}$/.test(k)) throw new Refus("Cet appareil ne peut pas recevoir de notifications.");
      const { count } = await sb.from("appareils").select("endpoint", { count: "exact", head: true }).eq("proprio", moi.id); if ((count ?? 0) >= 8) await sb.from("appareils").delete().eq("proprio", moi.id);
      const { error } = await sb.from("appareils").upsert({ endpoint: u, proprio: moi.id, p256dh: p, auth: k }); if (error) throw error;
      const n = await envoie([{ endpoint: u, p256dh: p, auth: k }], { titre: "Notifications activées", texte: "Tu seras prévenu ici des absents et des changements de dernière minute.", lieu: "" });
      if (!n) throw new Refus("L'appareil a été enregistré, mais la notification d'essai n'est pas partie. Réessaie."); return rep({ ok: true });
    }
    if (action === "desabonne") { await sb.from("appareils").delete().eq("proprio", moi.id).eq("endpoint", String(a.endpoint ?? "")); return rep({ ok: true }); }
    if (moi.role !== "admin") throw new Refus("Réservé à l'administrateur.", 403);
    if (action === "admin") {
      const [p, t, c, f, r1, r2] = await Promise.all([sb.from("profils").select().order("cree_le"), sb.from("trafic").select().gte("jour", new Date().toISOString().slice(0, 8) + "01"), sb.from("reglages").select().eq("cle", "code_invitation").single(), sb.from("fichiers").select().is("proprio", null), ...["maj.yml", "nba.yml"].map((w) => gh(`workflows/${w}/runs?per_page=6`).then((r) => r.ok ? r.json() : null).catch(() => null))]);
      // deno-lint-ignore no-explicit-any
      const runs = (r: any) => r?.workflow_runs?.map((x: any) => ({ q: x.created_at, f: x.updated_at, s: x.status, c: x.conclusion, u: x.html_url })) ?? null;
      return rep({ profils: p.data, octets: (t.data ?? []).reduce((s, x) => s + Number(x.octets), 0), code: c.data?.valeur, fichiers: f.data, foot: runs(r1), nba: runs(r2) });
    }
    if (action === "lancer") {
      const m = MODES[a.mode]; if (!m) throw new Refus("Synchronisation inconnue.");
      const r = await gh(`workflows/${m[0]}/dispatches`, { ref: "main", inputs: { mode: m[1] } });
      if (!r.ok) { console.error("github", r.status); throw new Refus(r.status === 401 || r.status === 403 || r.status === 404 ? "GitHub refuse le jeton GH_JETON : vérifie sa date et son droit « Actions : lecture et écriture »." : "GitHub ne répond pas.", 502); }
      return rep({ ok: true });
    }
    if (action === "code") { const v = crypto.randomUUID().slice(0, 8).toUpperCase(); await sb.from("reglages").update({ valeur: v }).eq("cle", "code_invitation"); return rep({ code: v }); }
    const { data: lui } = await sb.from("profils").select().eq("id", String(a.id ?? "")).maybeSingle(); if (!lui) throw new Refus("Compte introuvable.");
    if (action === "statut") {
      if (lui.id === moi.id) throw new Refus("Tu ne peux pas changer ton propre accès."); if (!["actif", "refuse", "bloque"].includes(a.statut)) throw new Refus("Statut inconnu.");
      await sb.from("profils").update({ statut: a.statut, ...(a.statut === "actif" ? { valide_le: new Date().toISOString() } : {}) }).eq("id", lui.id); return rep({ ok: true });
    }
    if (action === "supprimer") {
      if (lui.id === moi.id) throw new Refus("Tu ne peux pas supprimer ton propre compte.");
      await sb.storage.from("donnees").remove([`galeries/${lui.id}-foot.gz`, `galeries/${lui.id}-nba.gz`]); const { error } = await sb.auth.admin.deleteUser(lui.id); if (error) throw new Refus("Suppression impossible.", 500); return rep({ ok: true });
    }
    if (action === "motdepasse") {
      const { data: u } = await sb.auth.admin.getUserById(lui.id), { data, error } = await sb.auth.admin.generateLink({ type: "recovery", email: u.user?.email ?? lui.email }); if (error) throw new Refus("Lien impossible à créer.", 500);
      return rep({ lien: `${SITE}${a.page === "/sorare-power-ranking/test.html" ? a.page : "/sorare-power-ranking/"}#cle=${data.properties.hashed_token}` });
    }
    throw new Refus("Action inconnue.");
  } catch (e) { if (e instanceof Refus) return rep({ erreur: e.message }, e.code); console.error(e); return rep({ erreur: "Un problème est survenu. Réessaie." }, 500); }
});
