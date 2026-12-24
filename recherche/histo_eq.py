import sys,os,json,collections;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip());U="martinobrie"
def essai(n,f,inner=False):
    t="query($s:String!){user(slug:$s){boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:common,first:2){nodes{... on TaskLineup{%s}}}}}"%(("taskAppearances{%s}"%f) if inner else f)
    try:r=api(t,s=U);print("RES ok",n,f,json.dumps(r["user"]["boardsLineups"]["nodes"][-1:])[:260],flush=True)
    except BaseException as e:print("RES non",f,str(e)[:170],flush=True)
for f in("id","createdAt","updatedAt","fixture{slug}","so5Fixture{slug}","date","startDate","endDate","gameWeek","step{id level target}","task{id}","board{title}","rank"):essai("eq",f)
for f in("anyPlayer{slug}","player{slug}","card{slug}","card{anyPlayer{slug}}","position","gameStat{id}","game{date}","anyGame{date}","playerGameScore{score}","anyPlayerGameStats{anyGame{date}}","score","status"):essai("app",f,True)
for sp,ra in(("FOOTBALL","common"),("FOOTBALL","limited"),("NBA","common"),("NBA","limited")):
    n=0;c=None;st=collections.Counter();lv=collections.Counter()
    try:
      for _ in range(6):
        d=api("query($s:String!,$a:String){user(slug:$s){boardsLineups(sport:%s,mode:CAREER,rarity:%s,first:50,after:$a){pageInfo{hasNextPage endCursor} nodes{__typename ... on TaskLineup{aasmState score step{level target}}}}}}"%(sp,ra),s=U,a=c)["user"]["boardsLineups"]
        for x in d["nodes"]:n+=1;st[x.get("aasmState")]+=1;lv[(x.get("step") or {}).get("target")]+=1
        c=d["pageInfo"]["endCursor"]
        if not d["pageInfo"]["hasNextPage"]:break
    except BaseException as e:print("RES",str(e)[:200])
    print("RES",sp,ra,n,dict(st),dict(lv),flush=True)
