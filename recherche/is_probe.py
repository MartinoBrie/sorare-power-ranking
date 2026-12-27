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
    for nm,typ in(("game","Game"),("anyGame","Game")):
        for f in("homeFormation{startingLineup{slug} bench{slug}}","homeFormation{__typename}","homeLineup{__typename}","lineups{__typename}","lineupsStatus","formationsPublished","homeStats{__typename}","playerGameStats{__typename}","homePlayers{__typename}","so5Lineups{__typename}","footballFormation{__typename}","homeFormation{zz}","minute","periodType"):
            val(nm+" "+f[:30],'{%s(id:"%s"){__typename date ... on %s{%s}}}'%(nm,I.split(":")[-1] if ":" in I else I,typ,f),420)
