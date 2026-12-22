"""Rassemble l'historique Premier League. Rien n'est publié : tout reste dans le cache GitHub."""
import json, os, sys, urllib.request, io
sys.path.insert(0, ".")
import sorare_collecte as S
os.makedirs("cache", exist_ok=True)
UA = {"user-agent": "Mozilla/5.0 outil-perso"}

def lire(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as f:
        return f.read()

URLS = {
    "fpl.json": "https://fantasy.premierleague.com/api/bootstrap-static/",
    "fpl_matchs.json": "https://fantasy.premierleague.com/api/fixtures/",
    "e0_2627.csv": "https://www.football-data.co.uk/mmz4281/2627/E0.csv",
    "e0_2526.csv": "https://www.football-data.co.uk/mmz4281/2526/E0.csv",
    "e0_2425.csv": "https://www.football-data.co.uk/mmz4281/2425/E0.csv",
    "e1_2526.csv": "https://www.football-data.co.uk/mmz4281/2526/E1.csv",
    "a_venir.csv": "https://www.football-data.co.uk/fixtures.csv",
}
for n, u in URLS.items():
    if os.path.exists("cache/" + n):
        continue
    try:
        d = lire(u)
        open("cache/" + n, "wb").write(d)
        print("OK ", n, len(d), d[:60] if n.endswith("csv") else "")
    except Exception as e:
        print("KO ", n, e)

STATS = """minsPlayed gameStarted goals goalAssist cleanSheet60 goalsConceded bigChanceCreated bigChanceMissed
 totalScoringAtt ontargetScoringAtt penaltyTaken attPenGoal penaltyWon assistPenaltyWon penaltyConceded ownGoals redCard
 errorLeadToGoal lastManTackle clearanceOffLine setPieceTaken cornerTaken penAreaEntries successfulFinalThirdPasses
 accuratePass saves wonContest duelWon interceptionWon effectiveClearance wonTackle possWon formationPlace"""
HISTO = """
query Histo($slug: String!, $after: String) {
  anyPlayer(slug: $slug) {
    ... on Player {
      slug displayName position optaId
      activeClub { slug }
      allPlayerGameScores(first: 50, after: $after) {
        pageInfo { hasNextPage endCursor }
        nodes { ... on PlayerGameScore {
          score allAroundScore scoringVersion positionTyped
          decisiveScore { totalScore }
          projectedScore scoreStatus
          anyPlayerGameStats { anyTeam { slug } ... on PlayerGameStats { %s } }
          footballGame {
            id date competition { slug }
            homeTeam { slug } awayTeam { slug } homeGoals awayGoals
            homeStats { ...Cotes } awayStats { ...Cotes }
          }
        } }
      }
    }
  }
}""" % STATS + S.EQUIPE
FUTUR = """
query Futur($slugs: [String!]) { players(slugs: $slugs) { ... on Player { slug optaId
  nextClassicFixtureProjectedScore nextClassicFixtureProjectedGrade { score reliabilityBasisPoints }
  anyFutureGameStats(first: 3) { ... on PlayerGameStats {
    footballPlayerGameScore { projectedScore projection { score grade } }
    footballGame { date homeStats { ... on FootballTeamGameStats { cleanSheetOdds winOddsBasisPoints threeGoalsOdds } } } } } } } }"""
if __name__ == "__main__" and not os.path.exists("cache/histo2.json"):
    api = S.Api(os.environ["SORARE_API_KEY"])
    clubs = S.pages(lambda c: api(S.CLUBS, slug="premier-league-gb-eng", after=c)["football"]["competition"]["clubs"])
    slugs = set()
    for cl in clubs:
        slugs |= {p["slug"] for p in S.pages(lambda c: api(S.EFFECTIF, slug=cl["slug"], after=c)["football"]["club"]["activePlayers"])}
    slugs = sorted(slugs)
    print("FUTUR", json.dumps(api(FUTUR, slugs=slugs[:4])["players"])[:1800])
    r = []
    for n, s in enumerate(slugs):
        after, tout, base = None, [], None
        while True:
            try:
                p = api(HISTO, slug=s, after=after)["anyPlayer"]
            except S.ErreurAPI as e:
                print("\nignoré", s, str(e)[:200]); break
            c = p.pop("allPlayerGameScores"); base = p
            tout += [x for x in c["nodes"] if x and x.get("footballGame")]
            if not c["pageInfo"]["hasNextPage"] or not tout or min(x["footballGame"]["date"] for x in tout) < "2025-08-01": break
            after = c["pageInfo"]["endCursor"]
        if base: r.append({**base, "scores": tout})
        if n % 50 == 0: print("  avance", n, len(tout), flush=True)
    json.dump(r, open("cache/histo2.json", "w"))
    print("joueurs", len(r), "requêtes", api.n)
