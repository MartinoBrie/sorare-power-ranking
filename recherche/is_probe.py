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

C='cards(first:%d,sport:%s,rarities:[common]){nodes{%s}}'
val("usedIn args",U%(C%(1,"FOOTBALL","usedIn(zz:1){__typename}")));val("usedIn t",U%(C%(50,"FOOTBALL","usedIn{__typename}")));val("usedIn zz",U%(C%(1,"FOOTBALL","usedIn{zz}")))
for a in("taskLineup","lineup","id","slug","name","so5Lineup","task","board","step","type"):val("usedIn "+a,U%(C%(1,"FOOTBALL","usedIn{%s}"%a)))
val("usedIn tl",U%(C%(50,"FOOTBALL","usedIn{... on TaskLineup{id aasmState}}")))
for a in("liveSo5Lineup{id}","openedSo5Lineups{id}","eligibleBoards{__typename}"):val("carte "+a,U%(C%(3,"FOOTBALL",a)))
val("args cards",U%"cards(zz:1){__typename}")
b=raw(U%"setBoard(sport:FOOTBALL,mode:CAREER){id steps{id}}")["data"]["user"]["setBoard"]
val("step",U%('step(id:"%s"){__typename id}'%b["steps"][-1]["id"]));val("board",U%('board(id:"%s"){__typename id}'%b["id"]))
for a in("steps","lineups","zz","userLineups","taskLineups","boardsLineups","myLineups{id}"):val("step "+a,U%('step(id:"%s"){__typename ... on CareerStep{%s}}'%(b["steps"][-1]["id"],a)))
for a in("so5Leaderboard","so5LeaderboardContenders"):pass
for f in ("TaskLineup","CareerStep","CareerBoard","SquadStep","SquadBoard","SquadLineup","LineupInterface","SetLineup","CareerLineup"):val("type "+f,U%("boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:1){nodes{__typename ... on %s{__typename}}}"%f))
