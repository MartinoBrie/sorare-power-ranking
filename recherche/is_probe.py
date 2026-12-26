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



P=raw(U%"boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:limited,first:20){nodes{... on TaskLineup{aasmState cancelledAt step{target} score taskAppearances{captain position score brut:score(withBonus:false) card{slug power anyPlayer{slug}} game{date statusTyped}}}}}")["data"]["user"]["boardsLineups"]["nodes"]
A=[(a,x["aasmState"]) for x in P for a in x["taskAppearances"] if a["game"]]
sl=sorted({a["card"]["anyPlayer"]["slug"] for a,_ in A});cs=sorted({a["card"]["slug"] for a,_ in A})
for f in ("anyGame{date statusTyped}","anyPlayerGameStats{anyGame{date statusTyped}}","scoreStatus","position","positionTyped","projectedScore"):
    val("champ "+f,'{anyPlayers(slugs:%s){nodes{slug playerGameScores(last:3){score %s}}}}'%(json.dumps(sl[:1]),f))
    val("champ2 "+f,'{players(slugs:%s){slug playerGameScores(last:3){score %s}}}'%(json.dumps(sl[:1]),f))
val("anyCards",'{anyCards(slugs:%s){slug power anyPlayer{slug}}}'%json.dumps(cs[:2]))
val("anyCards pgs",'{anyCards(slugs:%s){slug anyPlayer{slug playerGameScores(last:3){score scoreStatus}}}}'%json.dumps(cs[:1]))
val("futur",'{anyCards(slugs:%s){slug anyPlayer{slug anyFutureGameStats(first:2){... on PlayerGameStats{anyGame{date statusTyped}}}}}}'%json.dumps(cs[:1]))
for z in("nodes{score anyGame{date}}","nodes{score scoreStatus}"):val("all "+z,'{anyCards(slugs:%s){anyPlayer{allPlayerGameScores(first:2){%s}}}}'%(json.dumps(cs[:1]),z))
n=raw(U%"cards(first:3,sport:NBA,rarities:[common]){nodes{slug}}")["data"]["user"]["cards"]["nodes"];ns=[x["slug"] for x in n]
val("nba",'{anyCards(slugs:%s){power skinEdition{bonus} anyPlayer{playerGameScores(last:2){score scoreStatus anyGame{date statusTyped}} anyFutureGameStats(first:2){... on PlayerGameStatsBasketball{anyGame{date statusTyped}}}}}}'%json.dumps(ns[:1]))
import collections;print("RES statuts",collections.Counter((a["game"]["statusTyped"],s) for a,s in A))
