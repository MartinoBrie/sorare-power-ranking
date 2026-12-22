import os, json, urllib.request
def q(query, v=None):
    r = urllib.request.Request("https://api.sorare.com/graphql", json.dumps({"query": query, "variables": v or {}}).encode(),
        {"Content-Type": "application/json", "APIKEY": os.environ["SORARE_API_KEY"]})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {"http": e.code, "corps": e.read()[:600].decode()}
O = "{ starterOddsBasisPoints substituteOddsBasisPoints nonPlayingOddsBasisPoints reliability providerRedirectUrl }"
print("DOC", json.dumps(q('''{ a: __type(name:"PlayerGameStats"){ fields { name description isDeprecated deprecationReason } }
 b: __type(name:"PlayingStatusOdds"){ description fields { name description } } c: __type(name:"Player"){ fields { name description } } }'''))[:300])
d = q('''{ a: __type(name:"PlayerGameStats"){ fields { name description deprecationReason } } b: __type(name:"PlayingStatusOdds"){ description fields { name description } } c: __type(name:"Player"){ fields { name description deprecationReason } } }''')
for k, t in (d.get("data") or {}).items():
    if not t: continue
    print(k, t.get("description"))
    for f in t["fields"]:
        if k == "b" or "Odds" in f["name"] or "tarter" in f["name"]: print("  ", f)
r = q('{ searchPlayers(query:"Zeno Debast", sport: FOOTBALL, page:0, pageSize:3) { hits { player: anyPlayer { slug displayName } } } }')
print("RECH", json.dumps(r)[:600])
S = ["zeno-debast", "florian-richard-wirtz", "alisson-ramses-becker", "bruno-miguel-borges-fernandes", "matheus-luiz-nunes"]
r = q('''query($s:[String!]) { players(slugs:$s) { ... on Player { slug nextClassicFixtureProjectedScore nextClassicFixturePlayingStatusOdds %s
 anyFutureGameStats(first:2) { anyGame { date competition { slug } homeTeam { name } awayTeam { name } } ... on PlayerGameStats { fieldStatus a: footballPlayingStatusOdds %s b: footballPlayingStatusOdds(newVersion:true) %s } } } } }''' % (O, O, O), {"s": S})
print(json.dumps(r, indent=1)[:7000])
