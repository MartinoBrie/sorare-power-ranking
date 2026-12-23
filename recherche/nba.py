import os,json,time,sys,collections;sys.path.insert(0,".")
import sorare_collecte as S
a=S.Api(os.environ["SORARE_API_KEY"].strip())
def t(n,q,**v):
    try:r=a(q,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:3500]);return r
    except S.ErreurAPI as e:print("RES ERR",n,str(e)[:600])
r=t("set","{cardSet{currentSet(sport: NBA){slug name endDate}}}")
r=t("cartes",'query($a:String){user(slug:"martinobrie"){cards(first:50,after:$a,sport:NBA){totalCount pageInfo{hasNextPage endCursor} nodes{slug rarityTyped seasonYear power grade pictureUrl cardSet{slug} skinEdition{skinName variantName bonus} anyPositions anyPlayer{slug}}}}}')
C=[]
if r:
    c=None
    while True:
        r=a('query($a:String){user(slug:"martinobrie"){cards(first:50,after:$a,sport:NBA){pageInfo{hasNextPage endCursor} nodes{slug rarityTyped power cardSet{slug} skinEdition{skinName variantName bonus} anyPositions anyPlayer{slug}}}}}',a=c)["user"]["cards"];C+=r["nodes"];c=r["pageInfo"]["endCursor"]
        if not r["pageInfo"]["hasNextPage"]:break
    print("RES CARTES",len(C),collections.Counter((c["rarityTyped"],(c.get("cardSet") or {}).get("slug")) for c in C).most_common(8),collections.Counter(str(c.get("skinEdition")) for c in C).most_common(10),"joueurs",len({c["anyPlayer"]["slug"] for c in C}),collections.Counter(str(c["anyPositions"]) for c in C).most_common(9))
P=[c["anyPlayer"]["slug"] for c in C][:2]+["stephen-curry-19880314"]
STAT="... on PlayerGameStatsBasketball{minsPlayed points rebounds assists steals blocks turnovers threePointsMade doubleDouble tripleDouble onGameSheet playedInGame playedInLineup projectedMinsPlayed projectedPoints projectedRebounds projectedAssists projectedSteals projectedBlocks projectedTurnovers projectedThreePointsMade projectedDoubleDouble projectedTripleDouble anyTeam{slug name} anyGame{id date homeScore awayScore homeTeam{slug name} awayTeam{slug name} competition{slug}}}"
for s in P[:3]:
    t("joueur",'query($s:String!){anyPlayer(slug:$s){slug displayName sport gameplayTier avatarPictureUrl squaredPictureUrl anyPositions cardPositions activeClub{slug name shortName pictureUrl} activeInjuries{kind status details expectedEndDate active startDate} l5:averageScore(type:LAST_FIVE_SO5_AVERAGE_SCORE) l10:averageScore(type:LAST_TEN_PLAYED_SO5_AVERAGE_SCORE) l15:averageScore(type:LAST_FIFTEEN_SO5_AVERAGE_SCORE) nextDailyFixtureProjectedScore nextClassicFixtureProjectedScore ... on NBAPlayer{slug}}}',s=s)
    t("futur",'query($s:String!){anyPlayer(slug:$s){anyFutureGameStats(first:4){'+STAT+'}}}',s=s)
    t("passé",'query($s:String!){anyPlayer(slug:$s){allPlayerGameScores(last:4){nodes{score projectedScore scoreStatus ... on BasketballPlayerGameScore{projection{score reliabilityBasisPoints grade} basketballPlayerGameStats{'+STAT.replace("... on PlayerGameStatsBasketball{","")[:-1]+'}}}}}}',s=s)
t("news",'{anyPlayer(slug:"stephen-curry-19880314"){news(last:3){__typename}}}')
t("equipe",'{anyPlayer(slug:"stephen-curry-19880314"){activeClub{slug name upcomingGames(first:10){id date homeTeam{slug} awayTeam{slug} competition{slug}} activePlayers(first:30){nodes{slug displayName}}}}}')
