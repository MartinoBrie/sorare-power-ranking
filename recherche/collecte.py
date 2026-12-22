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
query Histo($slugs: [String!]) {
  players(slugs: $slugs) {
    ... on Player {
      slug displayName position
      activeClub { slug }
      playerGameScores(last: 65) {
        ... on PlayerGameScore {
          score allAroundScore scoringVersion positionTyped
          decisiveScore { totalScore }
          projectedScore
          anyPlayerGameStats { anyTeam { slug } ... on PlayerGameStats { %s } }
          footballGame {
            id date competition { slug }
            homeTeam { slug } awayTeam { slug } homeGoals awayGoals
            homeStats { ...Cotes } awayStats { ...Cotes }
          }
        }
      }
    }
  }
}""" % STATS + S.EQUIPE
if not os.path.exists("cache/histo.json"):
    api = S.Api(os.environ["SORARE_API_KEY"])
    clubs = S.pages(lambda c: api(S.CLUBS, slug="premier-league-gb-eng", after=c)["football"]["competition"]["clubs"])
    slugs = set()
    for cl in clubs:
        slugs |= {p["slug"] for p in S.pages(lambda c: api(S.EFFECTIF, slug=cl["slug"], after=c)["football"]["club"]["activePlayers"])}
    r = S.par_lots(api, HISTO, sorted(slugs), 8, "Historique")
    json.dump(r, open("cache/histo.json", "w"))
    print("joueurs", len(r), "requêtes", api.n)
