import os, sys, json, collections as C; sys.path.insert(0, ".")
import sorare_collecte as S
api = S.Api(os.environ["SORARE_API_KEY"])
Q = """query($slug:String!,$after:String){user(slug:$slug){cards(first:50,after:$after,sport:FOOTBALL,rarities:[limited,rare]){pageInfo{hasNextPage endCursor} nodes{
 slug inSeasonEligible seasonYear power grade xp anyPositions rarityTyped powerBreakdown{season xp scarcity collection} l5:averageScore(type:LAST_FIVE_SO5_AVERAGE_SCORE) l15:averageScore(type:LAST_FIFTEEN_SO5_AVERAGE_SCORE)
 anyPlayer{slug displayName anyPositions ... on Player{position cardPositions}}}}}}"""
K = S.pages(lambda c: api(Q, slug="martinobrie", after=c)["user"]["cards"])
for k in K:
    if "nunes" in k["slug"] and "matheus" in k["slug"]: print("NUNES", json.dumps(k))
print("cartes", len(K), "positions par carte", C.Counter(len(k["anyPositions"]) for k in K))
dif = [k for k in K if k["anyPositions"][0] != k["anyPlayer"]["position"]]
print("position carte != joueur", len(dif), "dont in-season", sum(k["inSeasonEligible"] for k in dif))
for k in dif[:14]: print("  ", k["slug"], k["inSeasonEligible"], k["anyPositions"], "joueur", k["anyPlayer"]["position"], k["anyPlayer"]["cardPositions"], k["anyPlayer"]["anyPositions"], k["l5"])
print("in-season : carte = 1re cardPositions", C.Counter(k["anyPositions"][0] == (k["anyPlayer"]["cardPositions"] or [None])[0] for k in K if k["inSeasonEligible"]))
print("puissance", C.Counter((k["inSeasonEligible"], k["grade"], k["power"], tuple((k["powerBreakdown"] or {}).items()), k["rarityTyped"]) for k in K).most_common(22))
P = """query($s:String!,$p:Position){anyPlayer(slug:$s){... on Player{slug position cardPositions a:averageScore(type:LAST_FIVE_SO5_AVERAGE_SCORE,position:$p) b:averageScore(type:LAST_FIFTEEN_SO5_AVERAGE_SCORE,position:$p)
 d5:averageScore(type:LAST_FIVE_AVERAGE_DECISIVE_SCORE,position:$p) d15:averageScore(type:LAST_FIFTEEN_AVERAGE_DECISIVE_SCORE,position:$p) a5:averageScore(type:LAST_FIVE_AVERAGE_ALL_AROUND_SCORE,position:$p) a15:averageScore(type:LAST_FIFTEEN_AVERAGE_ALL_AROUND_SCORE,position:$p)
 playerGameScores(last:15,position:$p){... on PlayerGameScore{score allAroundScore positionTyped decisiveScore{totalScore} anyGame{date} anyPlayerGameStats{... on PlayerGameStats{minsPlayed gameStarted}}}}
 cl:lowestPriceAnyCard(rarity:limited,inSeason:false){slug anyPositions} si:lowestPriceAnyCard(rarity:limited,inSeason:true){slug anyPositions}}}}"""
nu = next((k["anyPlayer"]["slug"] for k in K if "matheus" in k["slug"] and "nunes" in k["slug"]), "matheus-luiz-nunes")
for sl in (nu, "florian-wirtz"):
    for po in (None, "Defender", "Midfielder"):
        r = api(P, s=sl, p=po)["anyPlayer"]; g = sorted([x for x in r.pop("playerGameScores") if x], key=lambda x: x["anyGame"]["date"], reverse=True)
        print(sl, po, json.dumps(r)); print("    ", [(x["anyGame"]["date"][5:10], x["score"], x["allAroundScore"], (x["decisiveScore"] or {}).get("totalScore"), x["positionTyped"][:3], (x["anyPlayerGameStats"] or {}).get("minsPlayed")) for x in g[:8]])
