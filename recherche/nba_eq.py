import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,x,t=0):
    try:print("RES",n,json.dumps(api('{user(slug:"martinobrie"){%s}}'%x)["user"])[:430])
    except BaseException as e:
        m=str(e).replace("\n"," ")
        if t or "Did you mean" in m or "doesn't exist" not in m:print("RES non",n,m[:300])
A="{id aasmState step{target} taskAppearances{game{date statusTyped}}}"
for f in("lineup","lineups","taskLineup","taskLineups","currentLineup","currentTaskLineup","latestLineup","lastLineup","activeLineup","myLineup","task","tasks","attempts","lineupsCount","id","slug"):q("step "+f,"setBoard(sport:NBA,mode:CAREER){steps{%s{__typename}}}"%f if f not in("lineupsCount","id","slug") else "setBoard(sport:NBA,mode:CAREER){steps{%s}}"%f)
for f in("lineups","taskLineups","currentLineups","activeLineups","currentLineup","lineup","id","slug","tasks","currentStep","startDate","endDate","so5Competition"):q("board "+f,"setBoard(sport:NBA,mode:CAREER){%s}"%(f+("{__typename}" if f not in("id","slug","startDate","endDate") else "")))
for f in("last:5","first:50","first:5,after:null"):q("liste "+f,"boardsLineups(sport:NBA,mode:CAREER,%s){totalCount nodes{__typename}}"%f)
q("page","boardsLineups(sport:NBA,mode:CAREER,first:5){nodes{__typename} edges{cursor} pageInfo{hasNextPage}}",1)
for m in("SEASON","ARCADE","CLASSIC","DAILY","ARENA","WEEKLY","STREAK","PRO","SET"):q("mode "+m,"boardsLineups(sport:NBA,mode:%s,first:5){nodes{__typename}}"%m)
q("foot limited","boardsLineups(sport:FOOTBALL,mode:CAREER,first:8){nodes{... on TaskLineup{aasmState}}}",1)
q("foot limited rareté","boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:8){nodes{... on TaskLineup{aasmState}}}",1)
for f in("taskLineups","lineups","liveLineups","boardLineups","careerLineups","ongoingLineups","currentLineups"):q("user "+f,f+"(first:3){nodes{__typename}}")
