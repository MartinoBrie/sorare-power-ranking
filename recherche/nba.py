import os,json,time,sys,collections,re,urllib.request;sys.path.insert(0,".")
import sorare_collecte as S
a=S.Api(os.environ["SORARE_API_KEY"].strip())
def t(n,q,k=1800,**v):
    try:r=a(q,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:k]);return r
    except S.ErreurAPI as e:print("RES ERR",n,str(e)[:400])
ST="minsPlayed points rebounds assists steals blocks turnovers threePointsMade doubleDouble tripleDouble playedInGame onGameSheet projectedMinsPlayed projectedPoints projectedRebounds projectedAssists projectedSteals projectedBlocks projectedTurnovers projectedThreePointsMade projectedDoubleDouble projectedTripleDouble anyGame{date}"
for s in ["stephen-curry-19880314","nikola-jokic-19950219","josh-green-20001116"]:
    try:
        r=a('query($s:String!){anyPlayer(slug:$s){nextDailyFixtureProjectedScore nextClassicFixtureProjectedScore l10:averageScore(type:LAST_TEN_PLAYED_SO5_AVERAGE_SCORE) activeInjuries{kind status expectedEndDate} news(last:2){date headline notes} anyFutureGameStats(first:3){... on PlayerGameStatsBasketball{'+ST+'}} allPlayerGameScores(first:14){nodes{score projectedScore scoreStatus ... on BasketballPlayerGameScore{projection{score reliabilityBasisPoints grade} basketballPlayerGameStats{'+ST+'}}}}}}',s=s)["anyPlayer"]
        print("RES P",s,r["nextDailyFixtureProjectedScore"],r["nextClassicFixtureProjectedScore"],r["l10"],r["activeInjuries"],[(n["date"],n["headline"][:80]) for n in r["news"]])
        for f in r["anyFutureGameStats"]:print("RES  F",f["anyGame"]["date"][:16],f["projectedMinsPlayed"],f["projectedPoints"],f["projectedRebounds"],f["projectedAssists"])
        for n in r["allPlayerGameScores"]["nodes"]:
            b=n["basketballPlayerGameStats"];print("RES  G",b["anyGame"]["date"][:16],n["score"],"proj",n["projectedScore"],n["projection"],n["scoreStatus"],"min",b["minsPlayed"],b["projectedMinsPlayed"],"pts",b["points"],b["projectedPoints"],b["projectedRebounds"])
    except S.ErreurAPI as e:print("RES ERR",s,str(e)[:400])
t("multi",'query($s:[String!]){players(slugs:$s){__typename slug}}',s=["stephen-curry-19880314","nikola-jokic-19950219"])
t("anyc",'query($s:[String!]){anyCards(slugs:$s){slug anyPlayer{slug displayName ... on NBAPlayer{gameplayTier anyFutureGameStats(first:2){... on PlayerGameStatsBasketball{projectedMinsPlayed projectedPoints anyGame{date}}}}}}}',s=["josh-green-20001116-2026-common-049c5f70-4a3d-4a50-be5e-d9473817fe68","mitchell-robinson-19980401-2026-common-2bbf374a-74b1-49bc-b2b5-dd536e8b6587"])
t("match",'{game:anyGame(id:"f2ea19b6-8040-42ad-a934-976ed0d96c99"){id date ... on GameOfBasketball{anyPlayers{slug}}}}')
def g(n,u,k=300):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"sorare-power-ranking (projet perso, github.com/MartinoBrie)"}),timeout=25) as f:b=f.read();print("RES WEB",n,f.status,len(b),b[:k])
    except Exception as e:print("RES WEB",n,repr(e)[:200])
import datetime as D
et=D.datetime.utcnow()-D.timedelta(hours=5,minutes=40);et=et.replace(minute=et.minute//15*15)
g("pdf","https://ak-static.cms.nba.com/referee/injury/Injury-Report_"+et.strftime("%Y-%m-%d_%I_%M%p")+".pdf",20)
for h in("https://ak-static.cms.nba.com/robots.txt","https://www.rotowire.com/robots.txt","https://cdn.nba.com/robots.txt","https://official.nba.com/robots.txt"):g(h,h,1200)
