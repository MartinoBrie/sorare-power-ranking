"""Historique des matchs, par joueur ET par poste : Sorare note différemment un défenseur et un milieu."""
import json, os, time
import sorare_collecte as S
CACHE = "cache/histo2.json"
STATS = """minsPlayed gameStarted goals goalAssist cleanSheet60 goalsConceded bigChanceCreated bigChanceMissed
 totalScoringAtt ontargetScoringAtt penaltyTaken penaltyWon assistPenaltyWon penaltyConceded ownGoals redCard
 errorLeadToGoal lastManTackle clearanceOffLine setPieceTaken penAreaEntries successfulFinalThirdPasses saves"""
LIGNE = """... on PlayerGameScore {
        score allAroundScore positionTyped decisiveScore { totalScore } projectedScore
        anyPlayerGameStats { anyTeam { __typename slug } ... on PlayerGameStats { %s } }
        footballGame {
          id date statusTyped competition { slug }
          homeTeam { slug } awayTeam { slug } homeGoals awayGoals
          homeStats { ...Cotes } awayStats { ...Cotes }
        } }""" % STATS
LONG = """
query Long($slug: String!, $p: Position) {
  anyPlayer(slug: $slug) { ... on Player {
    allPlayerGameScores(first: 50, position: $p) { nodes { %s } } } } }""" % LIGNE + S.EQUIPE
COURT = """
query Court($slugs: [String!], $p: Position) {
  players(slugs: $slugs) { ... on Player {
    slug displayName
    playerGameScores(last: 15, position: $p) { %s } } } }""" % LIGNE + S.EQUIPE


def jouee(x):
    return x and x.get("footballGame") and (x["footballGame"].get("statusTyped") or "played") == "played"


def charger(voulus, longs, minutes=25):
    """voulus : {(slug, poste)} ; longs : ceux dont on veut une saison entière. Renvoie {"slug|poste": {...}}."""
    H = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    if not H and os.path.exists("cache/histo.json"):   # reprend l'ancien cache Premier League
        for s, p in json.load(open("cache/histo.json"))["j"].items():
            L = p["scores"]
            if L: H["%s|%s" % (s, L[0]["positionTyped"])] = {"slug": s, "displayName": p["displayName"], "long": True, "m": {x["footballGame"]["id"]: x for x in L}}
    api = S.Api(os.environ["SORARE_API_KEY"])
    class ParPoste:
        def __init__(self, p): self.p = p
        def __call__(self, q, slugs): return api(q, slugs=slugs, p=self.p)
    for p in sorted({p for _, p in voulus}):
        for j in S.par_lots(ParPoste(p), COURT, sorted(s for s, q in voulus if q == p), 10, "Derniers matchs, " + p):
            e = H.setdefault("%s|%s" % (j["slug"], p), {"slug": j["slug"], "m": {}}); e["displayName"] = j["displayName"]
            e["m"].update({x["footballGame"]["id"]: x for x in j["playerGameScores"] if jouee(x)})
    faire = [k for k in sorted(longs) if not H.get("%s|%s" % k, {}).get("long") and "%s|%s" % k in H]; t0 = time.time()
    print("  historiques longs à charger :", len(faire))
    for i, (s, p) in enumerate(faire):
        if time.time() - t0 > minutes * 60: print("  reste", len(faire) - i, "joueurs pour la prochaine fois"); break
        try: c = api(LONG, slug=s, p=p)["anyPlayer"]["allPlayerGameScores"]["nodes"]
        except S.ErreurAPI as e: print("  ignoré", s, str(e)[:120]); continue
        e = H["%s|%s" % (s, p)]; e["long"] = True
        for x in c:
            if jouee(x): e["m"].setdefault(x["footballGame"]["id"], x)
        if i % 200 == 0: print("  ", i, "/", len(faire), flush=True)
    os.makedirs("cache", exist_ok=True); json.dump(H, open(CACHE, "w")); print("  requêtes :", api.n)
    return H
