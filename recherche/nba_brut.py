"""Tous les matchs NBA (feuille, minutes, stats, projection Sorare). Reste dans le cache, jamais publié."""
import os,json,time,sys,datetime as D,collections;sys.path.insert(0,".")
import sorare_collecte as S
a=S.Api(os.environ["SORARE_API_KEY"].strip())
os.makedirs("cache",exist_ok=True);F="cache/nba.json"
B=json.load(open(F)) if os.path.exists(F) else {"liste":{},"feuilles":{},"jours":[]}
T0=time.time()
QJ='query($d:ISO8601DateTime,$f:ISO8601DateTime){competitionGames(sport:NBA,fromDate:$d,toDate:$f){competition{slug} games{... on GameOfBasketball{id date statusTyped homeScore awayScore homeTeam{slug} awayTeam{slug}}}}}'
QG='''query($g:ID!){anyGame(id:$g){... on GameOfBasketball{playerGameScores{score projectedScore scoreStatus ... on BasketballPlayerGameScore{basketballPlayer{slug} positionTyped basketballPlayerGameStats{anyTeam{slug} minsPlayed points rebounds assists steals blocks turnovers threePointsMade playedInGame onGameSheet projectedPoints projectedRebounds projectedAssists projectedSteals projectedBlocks projectedTurnovers projectedThreePointsMade projectedDoubleDouble projectedTripleDouble}}}}}}'''
def ligne(n):
    s=n["basketballPlayerGameStats"]
    return [n["basketballPlayer"]["slug"],(s["anyTeam"] or {}).get("slug"),n["positionTyped"],n["score"],n["projectedScore"],n["scoreStatus"],s["playedInGame"],s["onGameSheet"]]+[s[k] for k in("minsPlayed","points","rebounds","assists","steals","blocks","turnovers","threePointsMade")]+[s["projected"+k] for k in("Points","Rebounds","Assists","Steals","Blocks","Turnovers","ThreePointsMade","DoubleDouble","TripleDouble")]
auj=D.date.today()
def jours(d,f):
    while d<f:yield d;d+=D.timedelta(days=1)
err=0
P=[(D.date(2024,10,21),D.date(2025,6,25)),(D.date(2025,10,20),D.date(2026,6,25)),(D.date(2026,10,18),auj)]
for d,f in P[::-1]:
    for j in list(jours(d,f))[::-1]:
        k=j.isoformat()
        if k in B["jours"]:continue
        try:
            for c in a(QJ,d=k+"T12:00:00Z",f=(j+D.timedelta(days=1)).isoformat()+"T11:59:00Z")["competitionGames"]:
                for g in c["games"]:
                    if g:B["liste"][g["id"]]=[g["date"],c["competition"]["slug"],g["homeTeam"] and g["homeTeam"]["slug"],g["awayTeam"] and g["awayTeam"]["slug"],g["homeScore"],g["awayScore"],g["statusTyped"]]
            if j<auj-D.timedelta(days=2):B["jours"].append(k)
        except S.ErreurAPI as e:
            err+=1
            if err<4:print("RES ERR jour",k,str(e)[:300])
            if err>30:break
print("RES matchs",len(B["liste"]),collections.Counter((v[0][:7],v[1]) for v in B["liste"].values()).most_common(40),round(time.time()-T0))
n=0;err=0
for g,v in sorted(B["liste"].items(),key=lambda x:x[1][0],reverse=True):
    if g in B["feuilles"] or v[1]!="nba" or v[6]!="played":continue
    if time.time()-T0>int(os.environ.get("BUDGET","2700")):print("RES budget");break
    try:
        r=a(QG,g=g)["anyGame"]["playerGameScores"];B["feuilles"][g]=[ligne(x) for x in r if x];n+=1
        if n in(1,700,1500,2600):print("RES ex",v,len(r),B["feuilles"][g][:2])
    except S.ErreurAPI as e:
        err+=1
        if err<4:print("RES ERR match",str(e)[:300])
        if err>30:break
    if n%300==299:json.dump(B,open(F,"w"));print(n,round(time.time()-T0),flush=True)
json.dump(B,open(F,"w"))
print("RES feuilles",len(B["feuilles"]),"+",n,"err",err,round(time.time()-T0),collections.Counter(v[6] for v in B["liste"].values()))
