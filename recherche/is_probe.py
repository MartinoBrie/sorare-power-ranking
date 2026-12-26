import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def g(n,x,all=1,f=lambda r:r):
    try:print("RES",n,json.dumps(f(api(x)))[:430])
    except BaseException as e:
        m=str(e).replace("\n"," ")
        if all or "Did you mean" in m or "doesn't exist" not in m:print("RES non",n,m[:260])

L="football-26-29-dec-2026-seasonal-england-in_season_england_limited"
C='{so5{so5Leaderboard(slug:"%s"){%%s}}}'%L
for a in("zz:1",):
    for f in("so5Lineup","so5LineupsPaginated","so5RankingsPaginated","so5Rankings"):g("args "+f,C%(f+"(%s){__typename}"%a))
g("so5Lineup nu",C%"so5Lineup{id}")
for f in("so5Lineup","so5LineupsPaginated","so5Rankings","so5RankingsPaginated"):
    for a in('userSlug:"martinobrie"','slug:"martinobrie"','user:"martinobrie"','query:"martinobrie"','search:"martinobrie"','usersSlugs:["martinobrie"]','userSlugs:["martinobrie"]','id:"x"'):
        try:r=api(C%("%s(%s){__typename %s}"%(f,a,"nodes{id}" if f!="so5Lineup" else "id")))["so5"]["so5Leaderboard"];print("RES OK",f,a,json.dumps(r)[:200])
        except BaseException as e:
            m=str(e).replace("\n"," ")
            if "doesn't accept argument" not in m:print("RES non",f,a,m[:240])
F='{so5{so5Fixture(slug:"football-26-29-dec-2026"){%s}}}'
g("fixture so5LineupsPaginated args",F%"so5LineupsPaginated(zz:1){__typename}")
for a in('userSlug:"martinobrie"','first:2','usersSlugs:["martinobrie"]','userSlug:"martinobrie",first:10','userSlug:"martinobrie",draft:false'):
    g("fixture pag "+a,F%("so5LineupsPaginated(%s){nodes{id draft so5Leaderboard{slug} user{slug}}}"%a),1,lambda r:[(x["draft"],x["so5Leaderboard"],x["user"]["slug"]=="martinobrie") for x in r["so5"]["so5Fixture"]["so5LineupsPaginated"]["nodes"]][:6])
g("resultats args",F%'userFixtureResults(userSlug:"martinobrie"){so5LeaderboardContenders(first:50){nodes{so5Leaderboard{slug} so5Lineup{id draft}}}}')
for f in("so5LeaderboardContendersCount","mySo5Lineups{id}","so5LineupsCount","eligibleForReward","upcoming","lineupsCount","so5Lineups{id}"):g("resultats "+f,F%('userFixtureResults(userSlug:"martinobrie"){%s}'%f),0)
