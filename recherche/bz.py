import os,json,time,urllib.request,urllib.parse,urllib.error,collections
K=os.environ.get("BZZOIRO_API_KEY","").strip();print("RES clé présente",bool(K))
def api(p,**q):
    u="https://sports.bzzoiro.com/api/v2"+p+("?"+urllib.parse.urlencode(q) if q else "")
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"Authorization":"Token "+K,"Accept":"application/json","User-Agent":"sorare-power-ranking/1.0"}),timeout=40) as r:
                api.h={k:v for k,v in r.headers.items() if "ratelimit" in k.lower()};return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in(429,503) and i<3:time.sleep(3*(i+1));continue
            print("RES HTTP",e.code,p,e.read()[:200]);raise SystemExit
L=[];o=0
while True:
    r=api("/leagues/",limit=200,offset=o);L+=r["results"];o+=200
    if not r.get("next"):break
print("RES ligues",len(L),api.h,json.dumps(L[0])[:500])
W=[("england","premier league"),("spain","liga"),("germany","bundesliga"),("france","ligue 1")]
C=[l for l in L if any(c in json.dumps(l).lower() and n in str(l.get("name")).lower() for c,n in W)]
for l in C:print("RES L",json.dumps(l,ensure_ascii=False)[:330])
top=0
for l in C:
    if str(l.get("name")).lower() not in("premier league","laliga","la liga","bundesliga","ligue 1"):continue
    for a,b in(("2025-08-01","2025-10-31"),("2026-01-01","2026-05-31"),("2026-08-01","2026-10-15"),("2026-11-15","2026-12-22")):
        E=api("/events/",league_id=l["id"],status="finished",date_from=a,date_to=b,limit=200);R=E["results"]
        n=g=xg=xa=sh=shx=0;kp=kpx=0
        for e in R[::max(1,len(R)//5)][:5]:
            r=api(f"/events/{e['id']}/player-stats/",limit=200)
            if not top:
                top=1;print("RES E",json.dumps(e,ensure_ascii=False)[:700]);print("RES type",type(r).__name__,list(r)[:8] if isinstance(r,dict) else "")
            P=r if isinstance(r,list) else r.get("results") or r.get("players") or sum([v for v in r.values() if isinstance(v,list)],[])
            if top==1 and P:top=2;print("RES P",json.dumps(max(P,key=lambda x:x.get("minutes_played") or 0),ensure_ascii=False)[:3500])
            for x in P:
                if not x.get("minutes_played"):continue
                n+=1;xg+=x.get("expected_goals") is not None;xa+=x.get("expected_assists") is not None
                s=x.get("total_shots") or 0;sh+=s>0;shx+=s>0 and x.get("expected_goals") is not None
                k=x.get("key_pass") or x.get("key_passes") or 0;kp+=k>0;kpx+=k>0 and x.get("expected_assists") is not None
        print("RES",l["name"],l["id"],a,"matchs",E.get("count"),"| joueurs",n,"xG",xg,"xA",xa,"| avec tir",sh,"dont xG",shx,"| avec passe clé",kp,"dont xA",kpx)
