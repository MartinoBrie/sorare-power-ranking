#!/usr/bin/env python3
"""Aiguillage des mises à jour du site.

    python maj.py choix [mode]     quoi mettre à jour maintenant (écrit modes=… pour GitHub Actions)
    python maj.py collecte MODES   met à jour cache/brut.json, puis site/sorare-data.json

Modes : complet (la nuit : tout), prix (toutes les 4 h), matchs (à midi : cotes et absences de tous),
jour (chaque heure de l'après-midi : seulement les clubs qui jouent ce jour-là), galerie (bouton du site).
"""
import json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import sorare_collecte as S
BRUT, PARIS = "cache/brut.json", ZoneInfo("Europe/Paris")
SITE = "https://martinobrie.github.io/sorare-power-ranking/etat.json"
TOUT = ("complet", "prix", "matchs", "jour", "galerie")


def choix(maj, departs, t):
    """maj : dernière heure de chaque mise à jour ; departs : heures des prochains matchs ; t : maintenant (secondes)."""
    d = datetime.fromtimestamp(t, PARIS); age = lambda m: (t - maj.get(m, 0)) / 3600; M = []
    if (2 <= d.hour < 11 and age("complet") > 14) or age("complet") > 30:
        return ["complet"]
    if age("prix") >= 3.6: M.append("prix")
    midi = d.replace(hour=12, minute=0, second=0, microsecond=0).timestamp()
    if t >= midi:
        if maj.get("matchs", 0) < midi: M.append("matchs")
        elif any(t - 300 < x and datetime.fromtimestamp(x, PARIS).date() == d.date() for x in departs): M.append("jour")
    return M


def etat():
    try:
        with urllib.request.urlopen(SITE + "?t=%d" % time.time(), timeout=30) as f: return json.load(f)
    except Exception: return {}


def ts(x): return datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()


def collecte(modes):
    t = time.time(); vieux = {}
    if os.path.exists(BRUT): vieux = json.load(open(BRUT))
    if "complet" in modes or not vieux:
        subprocess.run([sys.executable, "-u", "sorare_collecte.py", "--pseudos", "pseudos.txt", "--sortie", BRUT], check=True)
        site = json.load(open(BRUT)); site["maj"] = {m: t for m in TOUT if m != "jour"}
    else:
        site = vieux; api = S.Api(os.environ["SORARE_API_KEY"].strip()); by = {p["s"]: p for p in site["players"]}; reg = api(S.REGLAGES)
        S.TAUX.update(reg["config"]["exchangeRate"]["rates"]["eth"]); rar = site["raretes"]; lgs = {c["lg"] for c in site["clubs"]}
        if "galerie" in modes:
            actuel = site["set"] = reg["cardSet"]["currentSet"]
            # comptes reliés depuis la dernière mise à jour de nuit
            for l in open("pseudos.txt", encoding="utf8"):
                l = l.split("#")[0].strip()
                if l and l not in [g["pseudo"] for g in site["galeries"]]: site["galeries"].append({"pseudo": l, "cards": []})
            for i, g in enumerate(site["galeries"]):
                try: cartes = S.pages(lambda c: api(S.CARTES, slug=g["pseudo"], after=c, rarities=S.TOUTES)["user"]["cards"])
                except (S.ErreurAPI, KeyError, TypeError) as e: print("  galerie %d gardée :" % (i + 1), type(e).__name__); continue
                g["cards"] = S.gardees(cartes, actuel); neufs = sorted({c["p"] for c in g["cards"]} - set(by)); print("  galerie %d : %d cartes, %d nouveaux joueurs" % (i + 1, len(g["cards"]), len(neufs)))
                for j in S.par_lots(api, S.req_joueurs(rar), neufs, 20, "Nouveaux joueurs") if neufs else []: by[j["slug"]] = S.joueur(j, rar); site["players"].append(by[j["slug"]])
            site["cards"] = site["galeries"][0]["cards"]
        a_moi = {c["p"] for g in site["galeries"] for c in g["cards"] if c["r"] != "common"}
        if "prix" in modes:
            q = S.req_joueurs(rar); i = q.index("limited_in:") if "limited_in:" in q else q.index(rar[0] + "_in:"); q = "query Prix($slugs: [String!]) { players(slugs: $slugs) { ... on Player { slug " + q[i:q.index("anyFutureGameStats")] + " } } }"
            for j in S.par_lots(api, q, sorted(s for s, p in by.items() if p["lg"] in lgs or s in a_moi), 20, "Prix"):
                by[j["slug"]]["price"] = {r: {k: S.prix((j.get("%s_%s" % (r, k)) or {}).get("liveSingleSaleOffer")) for k in ("in", "cl")} for r in rar}
        if "matchs" in modes or "jour" in modes:
            auj = datetime.fromtimestamp(t, PARIS).date(); joue = lambda c: any(ts(g["date"]) > t - 300 and datetime.fromtimestamp(ts(g["date"]), PARIS).date() == auj for g in c["games"])
            C = [c for c in site["clubs"] if "matchs" in modes or joue(c)]; noms = {c["s"] for c in C}
            for i, c in enumerate(site["clubs"]):
                if c["s"] in noms:
                    try: site["clubs"][i] = S.calendrier(api, c["s"], c["lg"])
                    except (S.ErreurAPI, KeyError, TypeError) as e: print("  calendrier gardé :", c["s"], str(e)[:100])
            q = S.JOUEURS.replace("%PRIX%", ""); qui = sorted(s for s, p in by.items() if (p["games"] and ("matchs" in modes or p["games"][0].get("ts") in noms)) or ("matchs" in modes and (p["lg"] in lgs or s in a_moi)))
            for j in S.par_lots(api, q, qui, 20, "Joueurs"):
                n, p = S.joueur(j, []), by[j["slug"]]; p.update({k: v for k, v in n.items() if k not in ("price", "posc")})
        for m in modes: site["maj"][m] = t
        print("  requêtes Sorare :", api.n)
    import paliers; site["paliers"] = paliers.lire(S.Api(os.environ["SORARE_API_KEY"].strip()), "foot")
    import arene; site["arene"] = arene.lire(S.Api(os.environ["SORARE_API_KEY"].strip()), "complet" in modes) or site.get("arene")
    site["genere"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()); os.makedirs("site", exist_ok=True); os.makedirs("cache", exist_ok=True)
    json.dump(site, open(BRUT, "w", encoding="utf8"), ensure_ascii=False); json.dump(site, open("site/sorare-data.json", "w", encoding="utf8"), ensure_ascii=False)
    json.dump({"maj": site["maj"], "departs": sorted({ts(g["date"]) for c in site["clubs"] for g in c["games"] if g["cp"] == c["lg"] or g["cp"].startswith("uefa")})[:200]}, open("site/etat.json", "w"))


if __name__ == "__main__":
    if sys.argv[1] == "choix":
        voulu = (sys.argv[2:] or [""])[0]; e = etat(); M = [voulu] if voulu in TOUT else choix(e.get("maj", {}), e.get("departs", []), time.time())
        print("Mise à jour :", M or "rien à faire", "|", datetime.now(PARIS).strftime("%d/%m %H:%M"))
        if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write("modes=%s\n" % " ".join(M))
    else: collecte(sys.argv[2:])
