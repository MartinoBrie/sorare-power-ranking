import json,urllib.request,urllib.error,datetime as D,collections,statistics as s,time
from zoneinfo import ZoneInfo
def lit(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"user-agent":"outil-perso-sorare/1"}),timeout=25) as r:return r.status,r.read()
    except urllib.error.HTTPError as e:return e.code,b""
    except Exception as e:return repr(e)[:90],b""
ET=ZoneInfo("America/New_York");A=[];st=collections.Counter();ex=[];nb=0
for k in range(1,25):
    d=(D.datetime.now(ET)-D.timedelta(days=k));c,b=lit(f"https://stats.nba.com/js/data/leaders/00_daily_lineups_{d:%Y%m%d}.json");time.sleep(.6)
    c2,b2=lit(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={d:%Y%m%d}")
    if not b or not b2:print("RES",d.date(),c,c2);continue
    N=dict(GSW="GS",NOP="NO",NYK="NY",SAS="SA",UTA="UTAH",WAS="WSH");h={}
    for e in json.loads(b2)["events"]:
        t=D.datetime.fromisoformat(e["date"].replace("Z","+00:00")).astimezone(ET)
        for x in e["competitions"][0]["competitors"]:h[x["team"]["abbreviation"]]=t
    for g in json.loads(b)["games"]:
        for q in("homeTeam","awayTeam"):
            P=g[q]["players"];cinq=[p for p in P if p.get("position")];a=g[q]["teamAbbreviation"];a=N.get(a,a);t=h.get(a);st[(len(cinq),)+tuple(sorted({p["lineupStatus"] for p in cinq}))]+=1
            if t is None or len(cinq)!=5:continue
            L=[(t-D.datetime.fromisoformat(p["timestamp"]).replace(tzinfo=ET)).total_seconds()/60 for p in cinq];A.append(min(L));nb+=1
            if len(ex)<5:ex.append((a,t.strftime("%H:%M"),[p["timestamp"][11:16] for p in cinq],[p["rosterStatus"] for p in cinq][:2]))
print("RES équipes",nb,"états",dict(st));A.sort();q=lambda z:round(A[int(z*(len(A)-1))]);print("RES minutes avant le match : 5% 25% 50% 75% 95%",[q(z) for z in(.05,.25,.5,.75,.95)]);print("RES exemples",ex)
