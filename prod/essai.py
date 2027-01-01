"""essai complet sans publication : cinq réels des derniers jours, reportés sur les prochains matchs"""
import json,datetime as D,sys,os,collections,time
import nba_maj as N
from modele import nba2,style_nba,cinq
N.nba2,N.style_nba,N.cinq=nba2,style_nba,cinq
api=N.S.Api(os.environ["SORARE_API_KEY"].strip());B=json.load(open(N.F));N.matchs(api,B);a,G,J=N.collecte(api,B)
vrai=cinq.lire;auj=D.datetime.now(cinq.ET).date()
def faux(eff,jours=None):
    R,info=vrai(eff,[auj-D.timedelta(k) for k in range(1,6)]);print("RES reconnus",len(R),"problèmes",info);d={}
    for (t,j),v in sorted(R.items()):d[t]=v
    return {(t,(auj+D.timedelta(k)).isoformat()):v for t,v in d.items() for k in range(0,4)},info[:3]
print("RES aujourd'hui",vrai({}, None)[1][:4]);cinq.lire=faux;t=time.time();N.calcule(B,J,G,a,api);print("RES durée",round(time.time()-t),"s")
d=json.load(open("sortie/nba.json"));L=[(p["n"],g["st"],g["av"],g["e"],g["mi"]) for p in d["players"] for g in p["games"][:1] if g.get("av")]
print("RES hausses",sorted(L,key=lambda x:x[2][0]-x[3])[:12]);print("RES baisses",sorted(L,key=lambda x:x[3]-x[2][0])[:8]);print("RES nb",len(L),"débutent",sum(g.get("st")==1 for p in d["players"] for g in p["games"][:1]),"incertains qui débutent",sum(1 for p in d["players"] for g in p["games"][:1] if g.get("st")==1 and (g.get("inc") or g.get("out"))))
import alertes
q=alertes.debuts(d["players"],min(alertes.ts(g["date"]) for p in d["players"] for g in p["games"][:1])-3600);print("RES alertes",[(x["titre"],x["texte"]) for x in alertes.lignes(q,set(q),"x",3)])
