import sys;sys.path.insert(0,".")
import supa,time,collections
G={g["id"]:g["sorare_slug"] for g in supa.gens()}
def lis():return supa.rest("compos?select=id,donnees,maj_le")
def saison(d):return [k for k in (d.get("teams") or {}) if k.startswith("pro-is")]
moi=[i for i,s in G.items() if s=="martinobrie"];assert len(moi)==1;moi=moi[0]
L=lis();print("RES comptes avec équipes In-Season, hors administrateur :",sum(bool(any(any(x["donnees"]["teams"][k]["c"]) for k in saison(x["donnees"]))) for x in L if x["id"]!=moi))
x=[x for x in L if x["id"]==moi][0];d=x["donnees"];T=d["teams"];K=saison(d)
print("RES à supprimer :",[(k.split("|")[0],k.split("|")[1][:7],k.split("|")[2],int(k.split("|")[3])+1,sum(map(bool,T[k]["c"]))) for k in K])
