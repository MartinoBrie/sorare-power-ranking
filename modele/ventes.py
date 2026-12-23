"""Prix de repli : moyenne des 3 dernières ventes en offre directe, pour les cartes que personne ne vend en ce moment.

Usage : python -m modele.ventes site/sorare-data.json
Les enchères, les achats immédiats et les ventes du marché ne comptent pas, ni les échanges et les lots de plusieurs cartes.
"""
import json, os, sys, time
import sorare_collecte as S
CACHE, MOIS, MAX, JOUR = "cache/ventes.json", 6, 900, 86400
GRANDS = {"premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr"}
CHAMPS = ("nodes { date amounts { eurCents usdCents gbpCents wei lamport } card { inSeasonEligible } deal { ... on TokenOffer "
          "{ type senderSide { anyCards { slug } } receiverSide { anyCards { slug } } } } }")


def directes(noeuds, saison):
    """Les 3 dernières ventes en offre directe d'une seule carte contre de l'argent."""
    v = []
    for n in noeuds or []:
        d = n.get("deal") or {}
        if d.get("type") != "DIRECT_OFFER" or (n.get("card") or {}).get("inSeasonEligible") != saison:
            continue
        cartes = [len((d.get(c) or {}).get("anyCards") or []) for c in ("senderSide", "receiverSide")]
        e = S.euros(n["amounts"])
        if sum(cartes) == 1 and e:
            v.append((n["date"], e))
    v = [e for _, e in sorted(v)[-3:]]
    return [round(sum(v) / len(v), 2), len(v)] if v else None


def main(chemin, maxi=MAX):
    site = json.load(open(chemin)); by = {p["s"]: p for p in site["players"]}
    api = S.Api(os.environ.get("SORARE_API_KEY", "")); S.TAUX.update(api(S.REGLAGES)["config"]["exchangeRate"]["rates"]["eth"])
    try: vu = json.load(open(CACHE))
    except (OSError, ValueError): vu = {}
    a_moi, voulus = set(), {}
    def ajoute(s, r, k):
        if s in by and by[s]["price"].get(r, {}).get(k) is None and r in by[s]["price"]: voulus.setdefault(s, set()).add((r, k))
    for g in site["galeries"]:
        for c in g["cards"]:
            if c["r"] != "common": ajoute(c["p"], c["r"], "in" if c["in"] else "cl"); a_moi.add(c["p"])
    for p in site["players"]:
        if p["lg"] in GRANDS:
            for r in p["price"]:
                for k in ("in", "cl"): ajoute(p["s"], r, k)
    t = time.time(); depuis = time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime(t - MOIS * 30.4 * JOUR))
    cle = lambda s, r, k: "%s|%s|%s" % (s, r, k)
    age = lambda s: min(vu.get(cle(s, r, k), [0])[0] for r, k in voulus[s])
    # d'abord mes cartes, puis les plus anciennes réponses
    file = sorted((s for s in voulus if t - age(s) > 3.5 * 3600), key=lambda s: (age(s) > 0, s not in a_moi, age(s)))[:maxi]
    for s in file:
        champs = " ".join('%s_%s: tokenPrices(last: 50, rarity: %s, seasonEligibility: %s, includePrivateSales: true, since: "%s") { %s }' % (
            r, k, r, "IN_SEASON" if k == "in" else "CLASSIC", depuis, CHAMPS) for r, k in sorted(voulus[s]))
        try: d = api("query($s: String!) { anyPlayer(slug: $s) { %s } }" % champs, s=s)["anyPlayer"]
        except S.ErreurAPI as e: print("  ignoré :", s, str(e)[:120]); continue
        for r, k in voulus[s]: vu[cle(s, r, k)] = [t, directes(d["%s_%s" % (r, k)]["nodes"], k == "in")]
    vu = {c: v for c, v in vu.items() if t - v[0] < 10 * JOUR}
    os.makedirs("cache", exist_ok=True); json.dump(vu, open(CACHE, "w"))
    n = 0
    for s, l in voulus.items():
        for r, k in l:
            v = vu.get(cle(s, r, k))
            if v and v[1]: by[s].setdefault("moy", {}).setdefault(r, {})[k] = v[1]; n += 1
    json.dump(site, open(chemin, "w", encoding="utf8"), ensure_ascii=False)
    mc = [c for c in site["cards"] if c["r"] != "common"]; k = lambda c: "in" if c["in"] else "cl"
    a = sum(by[c["p"]]["price"][c["r"]][k(c)] is not None for c in mc); m = sum(bool(by[c["p"]].get("moy", {}).get(c["r"], {}).get(k(c))) for c in mc)
    print("  ventes : %d joueurs interrogés sur %d sans annonce | %d moyennes | mes cartes : %d avec annonce, %d avec moyenne, %d sans prix sur %d" % (len(file), len(voulus), n, a, m, len(mc) - a - m, len(mc)))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else MAX)
