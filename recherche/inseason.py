import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,f=lambda r:r,l=1500,**v):
    try:r=api(t,**v);print("RES ok",n,json.dumps(f(r),ensure_ascii=False)[:l],flush=True);return r
    except BaseException as e:print("RES non",n,str(e)[:420],flush=True)

CF="engineConfiguration{activeClubs averageScores boost captain collection differentNationalities grade lineup multiGameScoreAggregator player positionStacks positions sameActiveClub scarcity season specialEditionCard specialEditionCards xpMultiplier}"

FX=[]
for t in("UPCOMING","LIVE"):FX.append(api("query{so5{so5Fixture(type:%s,sport:FOOTBALL){slug}}}"%t)["so5"]["so5Fixture"]["slug"])
B="query($s:String!){so5{so5Leaderboard(slug:$s){%s}}}"
for lg,k in(("england","england"),("france","france"),("spain","spain"),("germany","germany")):
    for ra in("limited","rare"):
        s=FX[0]+"-seasonal-%s-in_season_%s_%s"%(lg,k,ra)
        r=q("cfg "+lg+ra,B%("teamsCap cutOffDate startDate endDate so5LineupsCount "+CF),lambda r:{a:c for a,c in {**r["so5"]["so5Leaderboard"],**r["so5"]["so5Leaderboard"].pop("engineConfiguration")}.items() if c not in(None,[],{})},l=2600 if lg=="england" else 500,s=s)
q("dates",B%"displayedTypedRules{key descriptions{title}}",lambda r:[(x["key"],[d["title"] for d in x["descriptions"]]) for x in r["so5"]["so5Leaderboard"]["displayedTypedRules"]],l=1800,s=FX[0]+"-seasonal-england-in_season_england_limited")
q("suite","query{so5{so5Fixtures(sport:FOOTBALL,first:6){nodes{slug gameWeek aasmState cutOffDate endDate}}}}",l=1500)
q("suite2","query{so5{so5Fixtures(sport:FOOTBALL,first:12,aasmStates:[\"opened\",\"preparing\",\"scheduled\"]){nodes{slug gameWeek aasmState cutOffDate endDate}}}}",l=1800)
for f in("so5Fixtures(first:10){nodes{slug aasmState}}","futureSo5Fixtures{slug cutOffDate endDate}","allSo5Fixtures(first:3){nodes{slug}}","so5Leaderboards(first:1){nodes{slug}}"):q(f[:30],"query{so5{%s}}"%f,l=500)
for u in('userFixtureResults(userSlug:"martinobrie"){__typename}','mySo5LeaderboardContenders{id}','so5LeaderboardContenders(first:2){nodes{id}}'):
    q("fx "+u[:40],'query{so5{so5Fixture(slug:"%s"){%s}}}'%(FX[1],u),l=600)
for u in('so5LeaderboardContenders(first:3){nodes{id}}','so5Rankings(first:2){nodes{ranking score}}','so5Lineups(page:1,pageSize:2){nodes{id}}','so5LeaderboardContenders(userSlug:"martinobrie"){nodes{id}}'):
    q("lb "+u[:40],B%u,l=400,s=FX[1]+"-seasonal-england-in_season_england_limited")
q("user","query{user(slug:\"martinobrie\"){zzz}}")
