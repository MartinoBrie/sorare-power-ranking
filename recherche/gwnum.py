import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
Q='query{so5{so5Fixtures(sport:FOOTBALL,first:60){nodes{slug gameWeek %s}}}}'
bons=[]
for f in("displayName","shortDisplayName","seasonGameWeek","gameWeekDisplayName","displayGameWeek","gameWeekNumber","number","name","shortName","seasonalGameWeek","gameWeekInSeason","season{name}","season{startYear}","eventType","title","displayedGameWeek"):
    try:n=api(Q%f)["so5"]["so5Fixtures"]["nodes"];bons.append(f);print("RES ok",f,json.dumps([[x["gameWeek"],x[f.split("{")[0]]] for x in n[:12]])[:400])
    except BaseException as e:print("RES non",f,str(e)[:230].replace("\n"," "))
n=api(Q%" ".join(bons))["so5"]["so5Fixtures"]["nodes"]
print("RES tout",json.dumps([[x["slug"][9:]]+[x[f.split("{")[0]] for f in bons] for x in n[40:60]])[:450])
