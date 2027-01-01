"""Ventes réelles des cartes, et prix de repli quand personne ne vend.

Usage : python -m modele.ventes site/sorare-data.json [nombre de joueurs à interroger]
Seules comptent les ventes d'une carte contre de l'argent entre joueurs : ni enchères Sorare, ni échanges, ni lots.
Repli (cartes sans annonce) : moyenne des 3 dernières ventes en offre directe.
"""
import json, os, sys, time
from datetime import datetime
import sorare_collecte as S
CACHE, MOIS, MAX, JOUR = "cache/ventes2.json", 6, 900, 86400
GRANDS = {"premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr"}
CHAMPS = ("nodes { date amounts { eurCents usdCents gbpCents wei lamport } card { inSeasonEligible } deal { ... on TokenOffer "
          "{ type senderSide { anyCards { slug } } receiverSide { anyCards { slug } } } } }")


def lues(noeuds, saison):
    """[moment, prix, 1 si offre directe], de la plus ancienne à la plus récente."""
    v = []
    for n in noeuds or []:
        d = n.get("deal") or {}
        if not d.get("type") or (n.get("card") or {}).get("inSeasonEligible") != saison: continue
        e = S.euros(n["amounts"])
        if sum(len((d.get(c) or {}).get("anyCards") or []) for c in ("senderSide", "receiverSide")) == 1 and e:
            v.append([int(datetime.fromisoformat(n["date"].replace("Z", "+00:00")).timestamp()), round(e, 2), int(d["type"] == "DIRECT_OFFER")])
    return sorted(v)[-20:]


def main(chemin, maxi=MAX):
    site = json.load(open(chemin)); by = {p["s"]: p for p in site["players"]}
    try: vu = json.load(open(CACHE))
    except (OSError, ValueError): vu = {}
    a_moi, voulus = set(), {}
    for g in site["galeries"]:
        for c in g["cards"]:
            if c["r"] != "common" and c["p"] in by: voulus.setdefault(c["p"], set()).add((c["r"], "in" if c["in"] else "cl")); a_moi.add(c["p"])
    for p in site["players"]:
        if p["lg"] in GRANDS: voulus.setdefault(p["s"], set()).update((r, k) for r in p["price"] for k in ("in", "cl"))
    t = time.time(); depuis = time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime(t - MOIS * 30.4 * JOUR)); age = lambda s: vu.get(s, {}).get("t", 0)
    nu = lambda s: any(by[s]["price"].get(r, {}).get(k) is None for r, k in voulus[s]); file = [s for s in voulus if t - age(s) > (3.5 if nu(s) and s in a_moi else 20) * 3600]
    file = sorted(file, key=lambda s: (age(s) > 0, s not in a_moi, age(s)))[:maxi]
    if file:
        api = S.Api(os.environ.get("SORARE_API_KEY", "")); S.TAUX.update(api(S.REGLAGES)["config"]["exchangeRate"]["rates"]["eth"])
        for s in file:
            champs = " ".join('%s_%s: tokenPrices(last: 50, rarity: %s, seasonEligibility: %s, includePrivateSales: true, since: "%s") { %s }' % (
                r, k, r, "IN_SEASON" if k == "in" else "CLASSIC", depuis, CHAMPS) for r, k in sorted(voulus[s]))
            try: d = api("query($s: String!) { anyPlayer(slug: $s) { %s } }" % champs, s=s)["anyPlayer"]
            except S.ErreurAPI as e: print("  ignoré :", s, str(e)[:120]); continue
            vu[s] = {"t": t, **{"%s|%s" % (r, k): lues(d["%s_%s" % (r, k)]["nodes"], k == "in") for r, k in voulus[s]}}
        vu = {s: v for s, v in vu.items() if t - v["t"] < 15 * JOUR}; os.makedirs("cache", exist_ok=True); json.dump(vu, open(CACHE, "w"))
    n = 0
    for p in site["players"]: p.pop("moy", None)
    for s, l in voulus.items():
        for r, k in l:
            v = [e for q, e, d in vu.get(s, {}).get("%s|%s" % (r, k), []) if d and t - q < MOIS * 30.4 * JOUR][-3:]
            if v and by[s]["price"].get(r, {}).get(k) is None and r in by[s]["price"]: by[s].setdefault("moy", {}).setdefault(r, {})[k] = [round(sum(v) / len(v), 2), len(v)]; n += 1
    json.dump(site, open(chemin, "w", encoding="utf8"), ensure_ascii=False)
    mc = [c for c in site["cards"] if c["r"] != "common"]; k = lambda c: "in" if c["in"] else "cl"
    a = sum(by[c["p"]]["price"][c["r"]][k(c)] is not None for c in mc); m = sum(bool(by[c["p"]].get("moy", {}).get(c["r"], {}).get(k(c))) for c in mc)
    print("  ventes : %d joueurs interrogés, %d connus sur %d | %d prix de repli | mes cartes : %d avec annonce, %d avec moyenne, %d sans prix sur %d" % (len(file), len(set(vu) & set(voulus)), len(voulus), n, a, m, len(mc) - a - m, len(mc)))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else MAX)
