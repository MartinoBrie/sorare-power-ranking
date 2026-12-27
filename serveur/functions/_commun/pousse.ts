// Notifications des téléphones (Web Push). La clé privée reste dans les secrets du serveur
import webpush from "npm:web-push@3.6.7";
import { env, sb, SITE } from "./outils.ts";
export const CHOIX = ["abs", "banc", "hausse", "inc", "nuit"];
export type Appareil = { endpoint: string; p256dh: string; auth: string };
export type Message = { titre: string; texte: string; lieu: string; n?: number };
// seulement les services officiels d'Apple, Google, Mozilla et Microsoft : le serveur n'appelle aucune autre adresse
export const serviceConnu = (u: string) => { try { const x = new URL(u); return x.protocol === "https:" && /(^|\.)(push\.apple\.com|fcm\.googleapis\.com|push\.services\.mozilla\.com|notify\.windows\.com)$/.test(x.hostname); } catch { return false; } };
export async function envoie(A: Appareil[], m: Message) {
  let ok = 0;
  await Promise.all(A.map(async (a) => {
    if (!serviceConnu(a.endpoint)) return;
    try {
      const d = webpush.generateRequestDetails({ endpoint: a.endpoint, keys: { p256dh: a.p256dh, auth: a.auth } }, JSON.stringify(m), { vapidDetails: { subject: SITE + "/sorare-power-ranking/", publicKey: env("VAPID_PUBLIQUE"), privateKey: env("VAPID_PRIVEE") }, TTL: 5400, urgency: "high" });
      const r = await fetch(d.endpoint, { method: "POST", headers: Object.fromEntries(Object.entries(d.headers).filter(([k]) => k !== "Content-Length").map(([k, v]) => [k, String(v)])), body: new Uint8Array(d.body as unknown as Uint8Array), signal: AbortSignal.timeout(15000) }); await r.body?.cancel();
      if (r.ok) ok++; else { console.error("push", r.status); if (r.status === 404 || r.status === 410) await sb.from("appareils").delete().eq("endpoint", a.endpoint); }
    } catch (e) { console.error("push", String(e).slice(0, 200)); }
  }));
  return ok;
}
