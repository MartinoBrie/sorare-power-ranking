import sys,os,json,urllib.request,urllib.error
sys.path.insert(0,".");import sorare_collecte as S
def raw(q):
    r=urllib.request.Request(S.URL,json.dumps({"query":q}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":os.environ["SORARE_API_KEY"].strip()})
    try:return json.load(urllib.request.urlopen(r,timeout=60))
    except urllib.error.HTTPError as e:return json.loads(e.read())
def n(l,sel,k):
    o=[];a=""
    while 1:
        j=raw('{football{competition(slug:"%s"){%s(first:50%s){pageInfo{hasNextPage endCursor} nodes{%s}}}}}'%(l,k,a,sel))
        if j.get("errors"):return str(j["errors"][0]["message"])[:200]
        c=j["data"]["football"]["competition"][k];o+=[x.get("slug") for x in c["nodes"]]
        if not c["pageInfo"]["hasNextPage"]:return o
        a=',after:"%s"'%c["pageInfo"]["endCursor"]
for k in("teams","currentTeams","contestants","activeClubs","currentClubs","anyTeams","teamsInCompetition","club","team"):
    r=n("ligue-1-fr","slug",k);print("RES",k,len(r) if isinstance(r,list) else r)
for l in("premier-league-gb-eng","ligue-1-fr","bundesliga-de","laliga-es"):
    a=n(l,"slug","clubs");print("RES",l,"clubs",len(a) if isinstance(a,list) else a)
    b=n(l,"slug","teams");
    if isinstance(b,list) and isinstance(a,list):print("RES   teams",len(b),"mêmes",set(a)==set(b),sorted(set(a)^set(b))[:8])
