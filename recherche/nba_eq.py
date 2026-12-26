import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def g(n,x):
    try:print("RES",n,json.dumps(api(x))[:430])
    except BaseException as e:
        m=str(e).replace("\n"," ")
        if "Did you mean" in m or "doesn't exist" not in m:print("RES non",n,m[:260])
U='{user(slug:"martinobrie"){%s}}'
g("liste NBA maintenant",U%"boardsLineups(sport:NBA,mode:CAREER,rarity:common,first:5){nodes{... on TaskLineup{id aasmState}}}")
g("liste foot common",U%"boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:common,first:5){nodes{... on TaskLineup{id aasmState}}}")
g("board foot",U%"setBoard(sport:FOOTBALL,mode:CAREER){steps{target state}}")
for r in("custom_series","[common]","null"):g("rareté "+r,U%"boardsLineups(sport:NBA,mode:CAREER,rarity:%s,first:5){nodes{... on TaskLineup{id aasmState}}}"%r)
for s in("BASEBALL",):g("sport "+s,U%"boardsLineups(sport:%s,mode:CAREER,first:5){nodes{__typename}}"%s)
for f in("taskAppearances","taskAppearance","currentTaskAppearance","liveTaskAppearance","openTaskAppearance","taskLineup","currentTaskLineup","activeTaskLineup","taskLineups","currentLineup","liveSo5Lineup","openForTaskLineup","lineup","inLineup","usedInTask","lockedInTask","eligibleForTask"):
    g("carte "+f,U%"anyCards(first:2,sport:NBA){nodes{%s{__typename}}}"%f)
for f in("task(id:\"Tasks::Task:50114fdb-b347-4ad7-9607-2268ff549937\"){__typename}","node(id:\"Tasks::Task:50114fdb-b347-4ad7-9607-2268ff549937\"){__typename}","taskLineup(id:\"x\"){__typename}","board(id:\"x\"){__typename}","step(id:\"x\"){__typename}"):g(f[:22],"{%s}"%f)
for f in("lineups","publicLineups","userLineups(userSlug:\"martinobrie\")","lineupsCount","friendsLineups","bestLineups","contenders","leaderboard","rankings","participants"):g("palier "+f,U%("setBoard(sport:NBA,mode:CAREER){steps{... on CareerStep{%s{__typename}} __typename}}"%f))
