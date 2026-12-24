import sys;sys.path.insert(0,".")
import supa,time,collections
G={g["id"]:g["sorare_slug"] for g in supa.gens()}
def lis():return supa.rest("compos?select=id,donnees,maj_le")
def saison(d):return [k for k in (d.get("teams") or {}) if k.startswith("pro-is")]
moi=[i for i,s in G.items() if s=="martinobrie"];assert len(moi)==1;moi=moi[0]
L=lis();print("RES comptes avec équipes In-Season, hors administrateur :",sum(bool(any(any(x["donnees"]["teams"][k]["c"]) for k in saison(x["donnees"]))) for x in L if x["id"]!=moi))
x=[x for x in L if x["id"]==moi][0];d=x["donnees"];T=d["teams"];K=saison(d)
print("RES à supprimer :",[(k.split("|")[0],k.split("|")[1][:7],k.split("|")[2],int(k.split("|")[3])+1,sum(map(bool,T[k]["c"]))) for k in K])
av=len(T);d["teams"]={k:t for k,t in T.items() if k not in K}
supa.rest("compos?id=eq.%s&maj_le=eq.%s"%(moi,x["maj_le"].replace("+","%2B")),{"donnees":d,"maj_le":time.strftime("%Y-%m-%dT%H:%M:%S.000Z",time.gmtime())},"PATCH")
y=[y for y in lis() if y["id"]==moi][0]["donnees"];print("RES après : In-Season",len(saison(y)),"| Streaks et autres gardées",len(y["teams"]),"sur",av-len(K),"| identiques",y["teams"]==d["teams"])
