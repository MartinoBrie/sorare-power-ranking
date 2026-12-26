import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def g(n,x,all=1,f=lambda r:r):
    try:print("RES",n,json.dumps(f(api(x)))[:430])
    except BaseException as e:
        m=str(e).replace("\n"," ")
        if all or "Did you mean" in m or "doesn't exist" not in m:print("RES non",n,m[:260])
N=api('{so5{so5Fixtures(sport:FOOTBALL,first:6,aasmStates:["opened","started"]){nodes{slug gameWeek seasonGameWeek aasmState startDate cutOffDate}}}}')["so5"]["so5Fixtures"]["nodes"]
for x in N:print("RES",x)
U='userSlug:"martinobrie"'
for x in N[:4]:
    s=x["slug"];F='{so5{so5Fixture(slug:"%s"){%%s}}}'%s
    g(s+" contenders",F%("userFixtureResults(%s){so5LeaderboardContenders{nodes{so5Leaderboard{slug} so5Lineup{id draft cancelledAt}}}}"%U))
s=[x for x in N if x["seasonGameWeek"]==43] or N;s=s[0]["slug"];F='{so5{so5Fixture(slug:"%s"){%%s}}}'%s
for f in("so5Lineups","mySo5Lineups","userSo5Lineups","lineups","so5LeaderboardsForUser","so5LineupsForUser","upcomingLineups","so5LineupsCount"):g("fixture "+f,F%(f+"{__typename}"),0)
for f in("so5Lineups","lineups","liveLineups","upcomingLineups","so5LineupsCount","contenders","hasLineups","rewards","so5Rankings"):g("resultats "+f,F%("userFixtureResults(%s){%s{__typename}}"%(U,f)),0)
L=s+"-seasonal-england-in_season_england_limited"
for f in('mySo5Lineups{id}','so5Lineups(%s){id}'%U,'so5LineupsPaginated(first:2){nodes{id}}','so5Lineups(first:2){nodes{id}}','so5RankingsPaginated(first:2){nodes{id}}','so5LineupsCount','so5Rankings(first:2){nodes{so5Lineup{id user{slug}}}}','userLineups(%s){id}'%U,'contenders{id}'):g("classement "+f[:34],'{so5{so5Leaderboard(slug:"%s"){slug %s}}}'%(L,f),0,lambda r:{k:(len(v.get("nodes",[])) if isinstance(v,dict) else v) for k,v in r["so5"]["so5Leaderboard"].items()})
for f in("so5Lineups(first:5)","liveSo5Lineups","upcomingSo5Lineups(first:5)","so5LineupsForFixture","currentSo5Lineups"):g("user "+f,'{user(slug:"martinobrie"){%s{nodes{id}}}}'%f,0)
c=json.load(open("recherche/c.json"))if os.path.exists("recherche/c.json") else None
for f in("liveSo5Lineup{id}","openSo5Lineup{id}","so5LineupsCount","liveSo5Lineups{id}","so5Lineups{id}","currentSo5Lineup{id}","upcomingSo5Lineup{id}","so5Appearances(first:2){nodes{id}}","lineups{id}","blockchainId liveSo5Lineup{id}"):g("carte "+f,'{user(slug:"martinobrie"){footballCards:anyCards(first:3,sport:FOOTBALL,rarities:[limited]){nodes{%s}}}}'%f,0)
