import os,json,sys;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,**v):
    try:r=api(t,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:3500],flush=True);return r
    except Exception as e:print("RES",n,"ERREUR",str(e)[:500],flush=True)
U=lambda n,x:q(n,"query($s:String!){user(slug:$s){%s}}"%x,s="martinobrie")
for sp in("FOOTBALL","NBA"):
    U("squad boards "+sp,"boards(sport:%s,mode:SQUAD){title steps{level target}}"%sp)
    U("squad lineups "+sp,"boardsLineups(sport:%s,mode:SQUAD,first:4){nodes{__typename ... on TaskLineup{score aasmState step{__typename level target ... on SquadStep{state minimumLineupsToStartStep totalLineups totalScore}} board{title steps{level target ... on SquadStep{minimumLineupsToStartStep totalLineups totalScore state}}}}}}"%sp)
    U("squad top "+sp,"boardsLineups(sport:%s,mode:SQUAD,first:1){nodes{... on TaskLineup{step{... on SquadStep{level target state squadLeaderboardLineups{ranking lineup{user{slug}}}}}}}}"%sp)
