import sys,os,json,time,urllib.request,urllib.error;sys.path.insert(0,".")
from datetime import datetime,timezone
import sorare_collecte as S,supa
K=os.environ["SORARE_API_KEY"].strip()
def raw(q):
    r=urllib.request.Request(S.URL,json.dumps({"query":q}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":K})
    try:return json.load(urllib.request.urlopen(r,timeout=60))
    except urllib.error.HTTPError as e:return {"errors":[{"message":e.read()[:200].decode("utf8","replace")}]}
now=lambda:datetime.now(timezone.utc);T=lambda g:datetime.fromisoformat(g["date"].replace("Z","+00:00"))
G={}
for st in("started","opened"):
    for f in ((raw('{so5{so5Fixtures(sport:FOOTBALL,first:3,aasmStates:["%s"]){nodes{slug}}}}'%st).get("data") or {}).get("so5",{}).get("so5Fixtures",{}).get("nodes") or []):
        for g in ((raw('{so5{so5Fixture(slug:"%s"){anyGames{id date statusTyped}}}}'%f["slug"]).get("data") or {}).get("so5",{}).get("so5Fixture") or {}).get("anyGames") or []:G[g["id"]]=g
P=sorted([g for g in G.values() if -40*60<(T(g)-now()).total_seconds()<3.2*3600],key=T);print("RES maintenant",now().strftime("%H:%M"),"UTC, matchs",len(P),flush=True)
if os.environ.get("BASE"):
    supa.service();q=lambda s:supa.gestion("database/query",{"query":s},"POST")
    print("RES appels 24 h",q("select status_code,count(*) n,max(created)::text m from net._http_response group by 1"));print("RES dernière réponse",q("select left(content,300) c from net._http_response order by created desc limit 1"))
    print("RES fiche nba",q("select maj::text from public.veille where cle='nba'"),"alertes par type",q("select type,count(*) n,count(pousse) e from public.alertes group by 1"))
vu={};fin=time.time()+float(sys.argv[1])*60
while P:
    for g in P:
        if g["id"] in vu and all(vu[g["id"]]):continue
        x=((raw('{anyGame(id:"%s"){statusTyped ... on Game{homeTeam{slug} homeFormation{startingLineup{slug} bench{slug}} awayFormation{startingLineup{slug} bench{slug}}}}}'%g["id"]).get("data") or {}).get("anyGame")) or {}
        if "homeTeam" not in x:continue
        n=lambda k,z:sum(len(a) if isinstance(a,list) else 1 for a in ((x.get(k) or {}).get(z) or []));c=[n(a,b) for a in("homeFormation","awayFormation") for b in("startingLineup","bench")]
        if vu.get(g["id"])!=c:vu[g["id"]]=c;print("RES",now().strftime("%H:%M"),"| match",g["date"][11:16],x["homeTeam"]["slug"],x["statusTyped"],"| dans %.0f min"%((T(g)-now()).total_seconds()/60),"| titulaires/banc",c,flush=True)
        time.sleep(.5)
    if time.time()>fin or P and all(all(vu.get(g["id"],[0])) for g in P):break
    time.sleep(90)
print("RES fin",now().strftime("%H:%M"))
