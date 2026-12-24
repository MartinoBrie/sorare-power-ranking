import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,f=lambda r:r,l=1500,**v):
    try:r=api(t,**v);print("RES ok",n,json.dumps(f(r),ensure_ascii=False)[:l],flush=True);return r
    except BaseException as e:print("RES non",n,str(e)[:420],flush=True)

CF="engineConfiguration{activeClubs averageScores boost captain collection differentNationalities grade lineup multiGameScoreAggregator player positionStacks positions sameActiveClub scarcity season specialEditionCard specialEditionCards xpMultiplier}"


B="query($s:String!){so5{so5Leaderboard(slug:$s){%s}}}"
F0="football-26-29-dec-2026";FP="football-18-22-dec-2026"
for ra in("limited","rare"):
    r=api(B%(CF),s=F0+"-seasonal-england-in_season_england_"+ra)["so5"]["so5Leaderboard"]["engineConfiguration"]
    for k,v in r.items():
        if v not in(None,[],{}):print("RES cfg",ra,k,json.dumps(v)[:380],flush=True)
NX=[x["slug"] for x in api('query{so5{so5Fixtures(sport:FOOTBALL,first:12,aasmStates:["opened","preparing","scheduled","started"]){nodes{slug gameWeek cutOffDate endDate aasmState}}}}')["so5"]["so5Fixtures"]["nodes"]]
print("RES suite",NX)
for lg in("england","france","spain","germany"):
    for fx in sorted(NX)[:0]+["football-26-29-dec-2026","football-29-dec-1-jan-2026","football-1-5-jan-2027","football-5-8-jan-2027","football-8-12-jan-2027"]:
        try:r=api(B%"cutOffDate teamsCap so5LineupsCount",s=fx+"-seasonal-%s-in_season_%s_limited"%(lg,lg))["so5"]["so5Leaderboard"];print("RES ouvert",lg,fx,r,flush=True)
        except BaseException as e:print("RES fermé",lg,fx,str(e)[:40],flush=True)
U='userFixtureResults(userSlug:"martinobrie"){so5LeaderboardContenders{nodes{so5Leaderboard{slug} so5Lineup{%s}}}}'
for fx in(FP,"football-22-25-dec-2026",F0):
    for f in("id","id so5Appearances{captain score brut:score(withBonus:false) bonus position card{slug power} game{date statusTyped}}","id so5Rankings{score ranking}","id so5Appearances{id}","id draft","id so5LineupBonuses{key}","id bonuses{key bonusBasisPoints}","id score","id so5Appearances{anyCard{slug power} captain score status position}"):
        q(fx[9:20]+f[:30],'query{so5{so5Fixture(slug:"%s"){%s}}}'%(fx,U%f),lambda r:[(n["so5Leaderboard"]["slug"][-34:],json.dumps(n["so5Lineup"])[:300]) for n in r["so5"]["so5Fixture"]["userFixtureResults"]["so5LeaderboardContenders"]["nodes"]],l=430)
