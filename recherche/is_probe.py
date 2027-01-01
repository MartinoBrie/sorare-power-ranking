import json,os,urllib.request,urllib.error,datetime as D,sys
def lit(u,h={}):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"user-agent":"outil-perso-sorare/1",**h}),timeout=25) as r:return r.status,r.read()
    except urllib.error.HTTPError as e:return e.code,b""
    except Exception as e:return repr(e)[:90],b""
for k in(-1,0):
    d=(D.datetime.utcnow()-D.timedelta(hours=5)+D.timedelta(days=k)).strftime("%Y%m%d")
    c,b=lit(f"https://stats.nba.com/js/data/leaders/00_daily_lineups_{d}.json");print("RES cinq NBA",d,c,len(b))
    if b:
        j=json.loads(b);g=(j.get("games") or [{}])[0];print("RES  matchs",len(j.get("games",[])),"clés",list(g)[:12],str(g.get("homeTeam"))[:500])
    c,b=lit(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={d}");print("RES ESPN",d,c,len(b))
    if b:
        ev=json.loads(b)["events"]
        for e in ev[:2]:
            c,b2=lit("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event="+e["id"]);j=json.loads(b2) if b2 else {};print("RES  ",e["shortName"],e["status"]["type"]["name"],c,list(j)[:25],"box",[len(s.get("athletes",[])) for p in j.get("boxscore",{}).get("players",[])[:1] for s in p["statistics"]],str(j.get("pickcenter"))[:200])
def raw(q):
    c,b=0,b""
    r=urllib.request.Request("https://api.sorare.com/graphql",json.dumps({"query":q}).encode(),{"content-type":"application/json","user-agent":"outil-perso-sorare/1","APIKEY":os.environ["SORARE_API_KEY"].strip()})
    try:return json.load(urllib.request.urlopen(r,timeout=40))
    except urllib.error.HTTPError as e:return json.loads(e.read())
for f in("starter","starting","isStarter","gameStarted","startedGame","projectedStarter","lineupStatus","startingFive","inStartingLineup"):
    j=raw('{anyPlayer(slug:"rudy-gobert"){anyFutureGameStats(first:1){... on PlayerGameStatsBasketball{%s}}}}'%f);print("RES Sorare",f,str(j)[:190])
