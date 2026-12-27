import { sorare } from "../serveur/functions/_commun/outils.ts";
for (const s of ["FOOTBALL", "NBA"]) { const r: any = await sorare(`{config{exchangeRate{rates}} cardSet{currentSet(sport:${s}){slug name}}}`, {}); console.log("RES", s, JSON.stringify(r.cardSet.currentSet), !!r.config.exchangeRate.rates.eth); if (!r.cardSet.currentSet?.slug) Deno.exit(1); }
Deno.exit(0);
