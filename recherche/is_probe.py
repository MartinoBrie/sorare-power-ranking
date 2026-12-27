import sys,os,json,re,time,collections,urllib.request,urllib.error;sys.path.insert(0,".")
import sorare_collecte as S
from datetime import datetime,timezone,timedelta
K=os.environ["SORARE_API_KEY"].strip()
def raw(q):
    time.sleep(.3);r=urllib.request.Request(S.URL,json.dumps({"query":q}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":K})
    try:return json.load(urllib.request.urlopen(r,timeout=60))
    except urllib.error.HTTPError as e:
        b=e.read().decode("utf8","replace")
        try:return json.loads(b)
        except Exception:return {"errors":[{"message":b[:200]}]}
def val(n,q,k=900):
    d=raw(q);print("RES",n,json.dumps(d.get("data"))[:k] if d.get("data") else "NON "+str([e["message"] for e in d.get("errors",[])])[:300],flush=True);return d.get("data")
now=datetime.now(timezone.utc);print("RES heure",now.isoformat()[:16])
FX=None
for st in('["started"]','["opened"]'):
    d=raw('{so5{so5Fixtures(sport:FOOTBALL,first:3,aasmStates:%s){nodes{slug gameWeek}}}}'%st);n=(d.get("data") or {}).get("so5",{}).get("so5Fixtures",{}).get("nodes") or [];print("RES fixtures",st,[x["slug"] for x in n]);FX=FX or (n[0]["slug"] if n else None)
G=[]
for f in("games","anyGames"):
    d=raw('{so5{so5Fixture(slug:"%s"){%s{id date statusTyped}}}}'%(FX,f))
    if d.get("data"):G=d["data"]["so5"]["so5Fixture"][f];print("RES via",f,len(G));break
    print("RES NON",f,[e["message"] for e in d.get("errors",[])][:2])
G=sorted(G,key=lambda g:g["date"]);T=lambda g:datetime.fromisoformat(g["date"].replace("Z","+00:00"))
print("RES statuts",collections.Counter(g["statusTyped"] for g in G))
P=[g for g in G if abs((T(g)-now).total_seconds())<5*3600];print("RES proches",[(g["date"][11:16],g["statusTyped"]) for g in P])
if P:
    g0=min(P,key=lambda g:abs((T(g)-now).total_seconds()));I=g0["id"]
    F="homeTeam{slug} awayTeam{slug} homeFormation{startingLineup{slug} bench{slug}} awayFormation{startingLineup{slug} bench{slug}}"
    print("RES id",I[:12])
    L=P[-5:]+[g for g in G if g["statusTyped"]=="scheduled"][:3]
    for g in L:
        d=raw('{anyGame(id:"%s"){date statusTyped ... on Game{%s}}}'%(g["id"],F));x=(d.get("data") or {}).get("anyGame")
        if not x:print("RES NON",[e["message"] for e in d.get("errors",[])][:2]);continue
        print("RES",x["date"][5:16],x["statusTyped"],x["homeTeam"]["slug"],[(x[k] and (len(x[k]["startingLineup"] or []),len(x[k]["bench"] or []))) for k in("homeFormation","awayFormation")],type((x["homeFormation"] or {}).get("startingLineup")).__name__,flush=True)
    d=raw("{%s}"%" ".join('g%d:anyGame(id:"%s"){statusTyped ... on Game{%s}}'%(k,g["id"],F) for k,g in enumerate(L[:3])));print("RES groupé",[e["message"] for e in d.get("errors",[])][:1] or "ok")
    sl=(raw('{anyGame(id:"%s"){... on Game{homeFormation{bench{slug}}}}}'%L[0]["id"])["data"]["anyGame"]["homeFormation"] or {}).get("bench") or [{"slug":"x"}]
    val("joueur",'{players(slugs:["%s"]){slug activeInjuries{status kind active startDate expectedEndDate details} activeSuspensions{reason startDate endDate} anyFutureGameStats(first:2){... on PlayerGameStats{fieldStatus footballPlayingStatusOdds{starterOddsBasisPoints} anyGame{id date statusTyped}}}}}'%sl[0]["slug"])
    val("futurs",'{players(slugs:["%s"]){activeClub{slug upcomingGames(first:2){id date}}}}'%sl[0]["slug"])
sys.path.insert(0,"sp")
import urllib.request as u
def g(p,b=None):
    r=u.Request("https://api.supabase.com/v1/projects/nlkydhrtfbqkpadvxpkq/"+p,json.dumps(b).encode() if b else None,{"Content-Type":"application/json","User-Agent":"gameweek","Authorization":"Bearer "+os.environ["SUPABASE_ACCESS_TOKEN"].strip()});return json.load(u.urlopen(r))
print("RES ext",g("database/query",{"query":"select name,default_version,installed_version from pg_available_extensions where name in ('pg_cron','pg_net','supabase_vault')"}))
