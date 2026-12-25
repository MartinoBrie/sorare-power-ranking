import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
Q='{user(slug:"martinobrie"){boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:12){nodes{__typename ... on TaskLineup{id aasmState %s step{target}}}}}}'
for f in("","cancelledAt","createdAt updatedAt","so5Appearances{status anyPlayer{slug} anyPlayerGameStats{anyGame{date statusTyped}}}","lineup{id}","so5Lineup{id cancelledAt}"):
    try:print("RES",f[:30],json.dumps(api(Q%f)["user"]["boardsLineups"]["nodes"])[:430])
    except BaseException as e:print("RES non",f[:30],str(e)[:300].replace("\n"," "))
