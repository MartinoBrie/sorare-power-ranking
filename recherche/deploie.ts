import "../serveur/functions/_commun/regles.ts";
import webpush from "npm:web-push@3.6.7"; import ece from "npm:http_ece@1.2.0"; import crypto from "node:crypto"; import { Buffer } from "node:buffer";
const v = webpush.generateVAPIDKeys(), r = crypto.createECDH("prime256v1"); r.generateKeys(); const auth = crypto.randomBytes(16), b = (x: Buffer) => x.toString("base64url");
const d = webpush.generateRequestDetails({ endpoint: "https://web.push.apple.com/x", keys: { p256dh: b(r.getPublicKey()), auth: b(auth) } }, JSON.stringify({ titre: "é" }), { vapidDetails: { subject: "https://martinobrie.github.io/sorare-power-ranking/", publicKey: v.publicKey, privateKey: v.privateKey }, TTL: 5400, urgency: "high" });
console.log("RES chiffrement", ece.decrypt(Buffer.from(d.body as any), { version: "aes128gcm", privateKey: r, authSecret: b(auth) }).toString("utf8"), Object.keys(d.headers).join(","));
// adresse d'appareil inventée : Apple doit refuser l'appareil, pas la signature
const q = await fetch("https://web.push.apple.com/QEssaiSansAppareil" + b(crypto.randomBytes(48)), { method: "POST", headers: Object.fromEntries(Object.entries(d.headers).filter(([k]) => k !== "Content-Length").map(([k, v]) => [k, String(v)])), body: new Uint8Array(d.body as any) });
console.log("RES Apple", q.status, (await q.text()).slice(0, 200));
Deno.exit(0);
