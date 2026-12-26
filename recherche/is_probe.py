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


import collections
for sp,r in(("FOOTBALL","limited"),("NBA","common"),("FOOTBALL","common")):
    n=0;c="null";K1=collections.Counter();ex=[]
    for _ in range(140):
        d=raw(U%('cards(first:50,after:%s,sport:%s,rarities:[%s]){pageInfo{hasNextPage endCursor} nodes{slug usedIn{__typename slug} openedSo5Lineups{id} liveSo5Lineup{id}}}'%(c,sp,r)))
        if not d.get("data"):print("RES",d);break
        q=d["data"]["user"]["cards"]
        for x in q["nodes"]:
            n+=1;u=x["usedIn"]
            if u:K1[u["__typename"]]+=1;ex.append(u["slug"])
            if x["openedSo5Lineups"]:K1["open"]+=1
            if x["liveSo5Lineup"]:K1["live"]+=1
        if not q["pageInfo"]["hasNextPage"]:break
        c=json.dumps(q["pageInfo"]["endCursor"])
    print("RES cartes",sp,r,n,dict(K1),collections.Counter(ex).most_common(12),flush=True)
C='cards(first:%d,sport:%s,rarities:[common]){nodes{%s}}'
for a in "title displayName label startDate endDate date game score cards captain url href rarity sport so5Leaderboard so5Fixture lineups status aasmState logoUrl pictureUrl kind user".split():val("usedIn "+a,U%(C%(1,"FOOTBALL","usedIn{%s}"%a)))
