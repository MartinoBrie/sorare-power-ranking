import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,f=lambda r:r,l=1500,**v):
    try:r=api(t,**v);print("RES ok",n,json.dumps(f(r),ensure_ascii=False)[:l],flush=True);return r
    except BaseException as e:print("RES non",n,str(e)[:420],flush=True)

CF="engineConfiguration{activeClubs averageScores boost captain collection differentNationalities grade lineup multiGameScoreAggregator player positionStacks positions sameActiveClub scarcity season specialEditionCard specialEditionCards xpMultiplier}"
r=None
for t in("UPCOMING","LIVE"):
    r2=q("fixture "+t,"query{so5{so5Fixture(type:%s,sport:FOOTBALL){slug gameWeek aasmState startDate endDate cutOffDate so5Leaderboards{slug displayName}}}}"%t,lambda r:{k:v for k,v in r["so5"]["so5Fixture"].items() if k!="so5Leaderboards"})
    if r2 and not r:r=r2
if r:
    A=r["so5"]["so5Fixture"]["so5Leaderboards"];print("RES nb",len(A));import re
    E=[(x["slug"],x["displayName"]) for x in A if re.search("england|premier|france|ligue|spain|germany|bundes|laliga",x["slug"]+x["displayName"],re.I)]
    print("RES noms",json.dumps(E or [(x["slug"],x["displayName"]) for x in A][:40],ensure_ascii=False)[:3300])
    s=next((a for a,_ in E if "limited" in a),(E or [(A[0]["slug"],0)])[0][0]) if A else None;print("RES choisi",s)
    B="query($s:String!){so5{so5Leaderboard(slug:$s){%s}}}"
    if s:
        for f in(CF,"displayedTypedRules{__typename key descriptions{title}}","displayedRules{__typename}","rules{__typename}","bonuses{key title bonusBasisPoints maxBonusBasisPoints description}","rarityType mainRarityType","teamsCap","seasonality","so5League{slug displayName}","division","benchSize","so5LeaderboardType","so5Competition{slug}","so5LineupsCount"):q(f[:40],B%f,s=s,l=2200)
for f in("so5Lineups(first:3){nodes{id}}","so5UserFixtureResults(first:2){nodes{id}}","so5FixtureResults{id}","latestSo5Lineups{id}"):q("user "+f[:30],"query{user(slug:\"martinobrie\"){%s}}"%f,l=400)
if r:
    for f in('userFixtureResults(userSlug:"martinobrie"){__typename}','userFixtureResults(userSlug:"martinobrie"){so5LeaderboardContenders{nodes{so5Lineup{id}}}}','so5LeaderboardContendersForUser(userSlug:"martinobrie"){id}'):q("fx "+f[:40],"query($f:String!){so5{so5Fixture(slug:$f){%s}}}"%f,f=r["so5"]["so5Fixture"]["slug"],l=500)
