import sys,os,json,re,urllib.request,urllib.error,itertools,time;sys.path.insert(0,".")
import sorare_collecte as S
K=os.environ["SORARE_API_KEY"].strip()
def raw(q):
    time.sleep(.28);r=urllib.request.Request(S.URL,json.dumps({"query":q}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":K})
    try:return json.load(urllib.request.urlopen(r,timeout=60))
    except urllib.error.HTTPError as e:
        b=e.read().decode("utf8","replace")
        try:return json.loads(b)
        except Exception:return {"errors":[{"message":b[:200]}]}
def val(n,q):
    d=raw(q);print("RES",n,json.dumps(d.get("data"))[:700] if d.get("data") else "NON "+str([e["message"] for e in d.get("errors",[])])[:300],flush=True)
U='{user(slug:"martinobrie"){%s}}'
for sp in("FOOTBALL","NBA"):val("etats "+sp,U%("setBoard(sport:%s,mode:CAREER){steps{target state}}"%sp))
I="Tasks::TaskLineup:0f800076-fe79-4700-b99a-021f448dd72d"
for q in('node(id:"%s"){__typename id}','nodes(ids:["%s"]){__typename id}','taskLineup(id:"%s"){__typename id}','task(id:"%s"){__typename id}','lineup(id:"%s"){__typename id}','boardLineup(id:"%s"){__typename id}','tasks{taskLineup(id:"%s"){__typename id}}','so5{so5Lineup(id:"%s"){__typename id}}'):val(q[:24],"{%s}"%(q%I))
val("rarete null",U%"boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:null,first:20){nodes{... on TaskLineup{aasmState board{id __typename ... on CareerBoard{rarity}}}}}")
for a in("boardId:\"x\"","aasmState:READY","states:[READY]","setBoard:true","season:\"x\"","set:true","cardSet:\"x\"","so5CompetitionSlug:\"x\"","custom:true","type:SET","rarities:[common]","boardSlug:\"x\"","taskId:\"x\"","live:true","finished:false","status:LIVE"):val("arg "+a,U%("boardsLineups(sport:FOOTBALL,mode:CAREER,first:2,%s){__typename}"%a))
N="lineup lineups taskLineup taskLineups myLineup myLineups userLineup userLineups liveLineup liveLineups currentLineup currentLineups activeLineup bestLineup lastLineup latestLineup setLineup setLineups setBoardLineups setBoards boardLineup boardLineups careerLineups soloLineups squadLineups openLineups lineupsPaginated taskAppearance taskAppearances liveTaskAppearance currentTaskAppearance appearances openAppearances task tasks currentTask userTasks taskCompletion score currentScore bestScore progress lineupScore cards usedCards lockedCards engagedCards cardsInLineups unavailableCards currentStep myCurrentStep step claim claims rewards attempts entries board boards taskBoard setBoardLineup liveTaskLineup activeTaskLineup inLineup usedIn locked lockedUntil eligible availability unavailable unavailabilityReason usage engaged".split()
T0=time.time()
def champs(nom,t):
    bon,vu=[],{}
    for x in N:
        d=raw(t%(x+"{__typename}"));m=" ".join(e["message"] for e in d.get("errors",[]))
        if "doesn't exist on type" in m and "'%s'"%x in m.split("doesn't")[0]:
            for z in re.findall(r"`(\w+)`",m):vu[z]=1
        else:bon.append((x,m[:110] or "OK"))
    print("RES",nom,bon,"| suggérés",sorted(vu),round(time.time()-T0),flush=True)
champs("User",U%"%s");champs("StepC",U%"setBoard(sport:FOOTBALL,mode:CAREER){steps{... on CareerStep{%s}}}");champs("Board",U%"setBoard(sport:FOOTBALL,mode:CAREER){%s}")
champs("Card",U%"cards(first:1,sport:FOOTBALL,rarities:[common]){nodes{%s}}");champs("Query","{%s}");champs("PlayerStat",U%"boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:1){nodes{... on TaskLineup{board{%s}}}}")
