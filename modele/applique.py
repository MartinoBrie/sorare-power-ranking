"""Ajoute au fichier du site les prévisions du modèle Premier League.

Usage : python -m modele.applique site/sorare-data.json
Données : API Sorare, et FPL Core Insights (https://github.com/olbauday/FPL-Core-Insights) pour les xG / xA.
Si une étape échoue, le fichier du site reste tel quel et la formule simple prend le relais.
"""
import json, os, sys, time, warnings
warnings.filterwarnings("ignore")
import sorare_collecte as S
from .modele import *
LIGUE, CACHE = "premier-league-gb-eng", "cache/histo.json"
STATS = """minsPlayed gameStarted goals goalAssist cleanSheet60 goalsConceded bigChanceCreated bigChanceMissed
 totalScoringAtt ontargetScoringAtt penaltyTaken penaltyWon assistPenaltyWon penaltyConceded ownGoals redCard
 errorLeadToGoal lastManTackle clearanceOffLine setPieceTaken penAreaEntries successfulFinalThirdPasses saves"""
HISTO = """
query Histo($slug: String!, $after: String, $n: Int!) {
  anyPlayer(slug: $slug) { ... on Player {
    slug displayName position
    allPlayerGameScores(first: $n, after: $after) {
      pageInfo { hasNextPage endCursor }
      nodes { ... on PlayerGameScore {
        score allAroundScore positionTyped decisiveScore { totalScore } projectedScore
        anyPlayerGameStats { anyTeam { slug } ... on PlayerGameStats { %s } }
        footballGame {
          id date statusTyped competition { slug }
          homeTeam { slug } awayTeam { slug } homeGoals awayGoals
          homeStats { ...Cotes } awayStats { ...Cotes }
        } } } } } } }""" % STATS + S.EQUIPE


def historique(slugs):
    """Historique de chaque joueur, gardé en cache et complété une fois par jour."""
    vieux = json.load(open(CACHE)) if os.path.exists(CACHE) else {"t": 0, "j": {}}
    H, neuf = vieux["j"], time.time() - vieux["t"] < 20 * 3600
    faire = [s for s in slugs if s not in H] if neuf else list(slugs)
    api = S.Api(os.environ["SORARE_API_KEY"])
    for i, s in enumerate(faire):
        connu = {x["footballGame"]["id"]: x for x in H.get(s, {}).get("scores", [])}; apres, base = None, None
        while True:
            try: p = api(HISTO, slug=s, after=apres, n=12 if connu else 50)["anyPlayer"]
            except S.ErreurAPI as e: print("  ignoré", s, str(e)[:120]); break
            c = p.pop("allPlayerGameScores"); base = p; lot = [x for x in c["nodes"] if x and x.get("footballGame")]
            deja = any(x["footballGame"]["id"] in connu for x in lot); connu.update({x["footballGame"]["id"]: x for x in lot})
            if deja or not lot or not c["pageInfo"]["hasNextPage"] or min(x["footballGame"]["date"] for x in lot) < "2025-08-01": break
            apres = c["pageInfo"]["endCursor"]
        if base: H[s] = {**base, "scores": [x for x in connu.values() if (x["footballGame"].get("statusTyped") or "played") == "played"]}
        if i % 100 == 0: print("  historique", i, "/", len(faire), flush=True)
    os.makedirs("cache", exist_ok=True)
    json.dump({"t": vieux["t"] if neuf else time.time(), "j": H}, open(CACHE, "w")); json.dump([H[s] for s in slugs if s in H], open("cache/histo_liste.json", "w"))


def main(chemin):
    site = json.load(open(chemin)); J = [p for p in site["players"] if p["lg"] == LIGUE]
    historique([p["s"] for p in J])
    d = sorare("cache/histo_liste.json"); p, _ = fpl(); r = relier(d, p); d, *_ = preparer(d, p, r)
    print("  joueurs reliés aux xG :", len(r), "| dernier match :", d[d.minsPlayed > 0].date.max(), "| dernier xG :", p.jour.max())
    prix = p.sort_values("jour").groupby("player_code").prix.last(); prix = r.set_index("j").player_code.map(prix)
    demain = pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=1)
    pos = {q["s"]: q["pos"] for q in J}; F = d.groupby("j").tail(1).copy()
    zero = [c for c in ("goals", "goalAssist", "aa", "score", "autre_pos", "neg_dec") if c in F]; F[zero] = 0.0
    F["date"], F["jour"], F["gid"], F["comp"], F["minsPlayed"], F["gameStarted"] = demain, demain.date(), "futur", LIGUE, 90.0, 1.0
    F[["lf", "la", "xg", "xa"]] = np.nan; F["pos"] = F.j.map(pos); F["prix"] = F.j.map(prix)
    V = variables(pd.concat([d, F], ignore_index=True), ajuste=True)
    A = V[(V.gid != "futur") & (V.comp == LIGUE) & (V.gameStarted == 1) & (V.date > "2025-08-01") & V.lf.notna()]
    B = V[V.gid == "futur"].set_index("j")
    M = d[(d.comp == LIGUE) & (d.dom == 1) & d.lf.notna()].drop_duplicates("gid").rename(columns={"eq": "hn", "adv": "an"})
    f = forces(M, demain.date(), 90, 3, ("lf", "la")); print("  entraînement :", len(A), "titularisations |", len(M), "matchs pour les forces d'équipes")
    L, ou = [], []
    for q in J:
        if q["s"] not in B.index: continue
        for g in q["games"]:
            if g.get("w") is not None and g.get("csOddsMe") and g.get("csOddsOpp"): x, src = lambdas(g["w"], g["d"], g["l"], g["csOddsMe"], g["csOddsOpp"]), "cotes"
            elif g.get("cp") == LIGUE:
                try: x, src = (f(g["ts"], g["os"]) if g["home"] else f(g["os"], g["ts"])[::-1]), "forces"
                except KeyError: continue
            else: continue
            z = B.loc[q["s"]].copy(); z["lf"], z["la"] = x; L.append(z); ou.append((g, src))
    T = pd.DataFrame(L).reset_index(drop=True)
    for c in T.columns:
        if T[c].dtype == object:
            try: T[c] = pd.to_numeric(T[c])
            except (ValueError, TypeError): pass
    P = mecanique(A, T, **CFG); n = 0
    for i, (g, src) in enumerate(ou):
        k = P.loc[i]
        if not np.isfinite(k.pred): continue
        g["m"] = {"e": round(float(k.pred), 1), "d": round(100 * float(k.pdec), 1), "a": round(float(k.eaa), 1), "h": round(100 * float(k.haut)), "x": [round(float(k.lf), 2), round(float(k.la), 2)], "s": src, "n": int(k.f_n)}; n += 1
    assert n > 300, "trop peu de prévisions (%d)" % n
    e = np.array([g["m"]["e"] for g, _ in ou if "m" in g]); assert 40 < e.mean() < 60 and e.std() < 15, "prévisions anormales"
    site["modele"] = {"ligue": LIGUE, "matchs": int(len(A)), "date": time.strftime("%Y-%m-%d")}
    json.dump(site, open(chemin, "w", encoding="utf8"), ensure_ascii=False)
    print("  prévisions :", n, "| moyenne", e.mean().round(1), "| cotes", sum(s == "cotes" for _, s in ou), "forces", sum(s == "forces" for _, s in ou))
    P["nom"] = [z.nom for z in L]; P["src"] = [s for _, s in ou]
    print(P[P.src == "cotes"].sort_values("pred", ascending=False)[["nom", "eq", "pos", "lf", "la", "eaa", "pdec", "haut", "pred", "f_n"]].head(25).round(2).to_string())
    pj = [(q["l5"], q.get("l5j"), B.f_l5.get(q["s"]), B.f_l5z.get(q["s"])) for q in J if q["s"] in B.index and q["l5"] is not None]; pj = pd.DataFrame(pj, columns=["L5 Sorare", "l5j", "joués", "avec absences"]).astype(float); print("  L5 Sorare comparé :", pj.corr().iloc[0].round(3).to_dict(), (pj.sub(pj["L5 Sorare"], axis=0)).abs().mean().round(2).to_dict(), "l5j/joués", round(pj["l5j"].corr(pj["joués"]), 3))
    print(P[P.nom.isin(["Erling Haaland", "Alexander Isak", "Alisson Becker", "Jordan Pickford"])][["nom", "lf", "la", "eaa", "pdec", "haut", "pred", "f_n"]].round(2).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
