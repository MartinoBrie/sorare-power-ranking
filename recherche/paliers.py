import os,json,sys;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,**v):
    try:r=api(t,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:3500],flush=True);return r
    except Exception as e:print("RES",n,"ERREUR",str(e)[:500],flush=True)
U=lambda n,x:q(n,"query($s:String!){user(slug:$s){%s}}"%x,s="martinobrie")
r=api("query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited,rare]){title ...on CareerBoard{configSlug rarities so5Competition{slug} endDate} steps{level target originalTarget}}}}",s="martinobrie")
for b in r["user"]["boards"]:print("RES pro",b["title"],b.get("configSlug"),b.get("rarities"),(b.get("so5Competition") or {}).get("slug"),[(x["target"],x["originalTarget"]) for x in b["steps"]])
r=api("query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[rare]){title steps{target}}}}",s="martinobrie")
print("RES rare",[(b["title"],[x["target"] for x in b["steps"]]) for b in r["user"]["boards"]][:4])
r=api("query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[common]){title steps{target}}}}",s="martinobrie");print("RES common",r)
r=api("query($s:String!){user(slug:$s){boards(sport:NBA,mode:CAREER,rarities:[limited]){title steps{target}}}}",s="martinobrie");print("RES nba pro",r)
r=api("query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){... on CareerBoard{steps{... on CareerProStep{level displayedTypedRules{__typename descriptions{title description}}}}}}}}",s="martinobrie")
try:print("RES règles",json.dumps(r["user"]["boards"][1]["steps"][:2],ensure_ascii=False)[:1500])
except Exception as e:print("RES règles",e)
for sp in("FOOTBALL","NBA"):
    U("squad boards "+sp,"boards(sport:%s,mode:SQUAD){title steps{level target}}"%sp)
    U("squad lineups "+sp,"boardsLineups(sport:%s,mode:SQUAD,first:4){nodes{__typename ... on TaskLineup{score aasmState step{__typename level target ... on SquadStep{state minimumLineupsToStartStep totalLineups totalScore}} board{title steps{level target ... on SquadStep{minimumLineupsToStartStep totalLineups totalScore state}}}}}}"%sp)
    U("squad top "+sp,"boardsLineups(sport:%s,mode:SQUAD,first:1){nodes{... on TaskLineup{step{... on SquadStep{level target state squadLeaderboardLineups{ranking lineup{user{slug}}}}}}}}"%sp)
