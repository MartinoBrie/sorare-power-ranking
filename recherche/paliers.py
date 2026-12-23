import os,json,sys;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,**v):
    try:r=api(t,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:3500],flush=True);return r
    except Exception as e:print("RES",n,"ERREUR",str(e)[:500],flush=True)
ST="steps{level target originalTarget}"
U=lambda n,x:q(n,"query($s:String!){user(slug:$s){%s}}"%x,s="martinobrie")
for sp in ("FOOTBALL","NBA"):
    U("squad "+sp,"squad(sport:%s){id name membersCount maxMembersCount currentStepLevel private}"%sp)
    q("squads "+sp,"{cardSet{searchSquads(first:3,sport:%s){nodes{id name membersCount maxMembersCount currentStepLevel captain{slug}}}}}"%sp)
U("boards","boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){id title %s}"%ST)
U("proBoards","proBoards(sport:FOOTBALL){id title %s}"%ST)
U("board","board(sport:FOOTBALL){id title %s}"%ST)
U("careerBoards","careerBoards(sport:FOOTBALL){id title %s}"%ST)
U("setBoardrar","setBoard(sport:FOOTBALL,mode:CAREER,rarity:limited){%s}"%ST)
U("setBoardcomp","setBoard(sport:FOOTBALL,mode:CAREER,so5Competition:\"seasonal-france\"){%s}"%ST)
U("lineups","boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:3){nodes{id __typename}}")
q("comp","{so5{so5Competition(slug:\"seasonal-france\"){displayName playableSo5LeaderboardGroupInterfaces{__typename displayName so5LeagueTracks{slug displayName so5Leaderboards{slug}}}}}}")
q("liste","{so5{so5Competitions(sport:FOOTBALL){slug displayName}}}")
r=q("capitaines","{cardSet{searchSquads(first:20,sport:FOOTBALL){nodes{captain{slug setBoard(sport:FOOTBALL,mode:SQUAD){__typename}}}}}}")
