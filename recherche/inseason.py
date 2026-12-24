import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,f=lambda r:r,l=1500,**v):
    try:r=api(t,**v);print("RES ok",n,json.dumps(f(r),ensure_ascii=False)[:l],flush=True);return r
    except BaseException as e:print("RES non",n,str(e)[:420],flush=True)
r=q("tournois","query{so5{upcomingSo5Fixture{slug gameWeek startDate endDate so5Leaderboards{slug displayName}}}}",lambda r:[(x["slug"].split("-",3)[-1] if 0 else x["slug"],x["displayName"]) for x in r["so5"]["upcomingSo5Fixture"]["so5Leaderboards"] if any(k in x["slug"] for k in("premier","england","france","ligue"))],3500)
if r:
    F=r["so5"]["upcomingSo5Fixture"];print("RES",F["slug"],F["startDate"],F["endDate"],len(F["so5Leaderboards"]))
    L=[x["slug"] for x in F["so5Leaderboards"] if any(k in x["slug"] for k in("england","premier")) and "limited" in x["slug"]] or [F["so5Leaderboards"][0]["slug"]];s=L[0];print("RES choisi",s,L)
    B="query($s:String!){so5{so5Leaderboard(slug:$s){%s}}}"
    for f in("title","rarityType","mainRarityType","teamsCap","lineupsCap","engineConfiguration{__typename}","engineConfiguration{captain}","engineConfiguration{bonuses{__typename}}","engineConfiguration{multiClubBonus}","rules{__typename}","rules{averageScores{type max}}","rules{sumOfAverageScores{max min}}","so5LeaderboardType","so5League{slug displayName}","seasonality","division","cutOffDate","lineupBonuses{__typename}","bonuses{__typename}","canSwapPlayers","substitutesCount","benchSize","zzz"):q(f,B%f,s=s,l=600)
