import sys,os,json,gzip;sys.path.insert(0,".")
import supa,sorare_collecte as S
from modele import blesses
D=json.loads(gzip.decompress(supa.req(supa.BASE+"/storage/v1/object/donnees/commun/nba.gz",h=supa.service(),brut=True)))
print("RES site : genere",D["genere"],"rapport",D["rapport"])
api=S.Api(os.environ["SORARE_API_KEY"].strip());noms={p["s"]:p["n"] for p in D["players"]}
V=[p for p in D["players"] if any(x in p["n"] for x in("Morant","Draymond","Stephen Curry"))]
for p in V:
    print("RES site",p["n"],{k:v for k,v in p.items() if k in("bl","ret","inj","b")},json.dumps([{k:g.get(k) for k in("date","opp","e","mi","out","inc")} for g in p["games"][:3]]))
    try:print("RES sorare",p["n"],json.dumps(api("query($s:String!){anyPlayer(slug:$s){activeInjuries{kind status expectedEndDate startDate}}}",s=p["s"])))
    except BaseException as e:print("RES sorare",str(e)[:200])
R,h=blesses.lire(noms);print("RES rapport lu",h,len(R));print("RES dedans",{str(k):v for k,v in R.items() if any(p["s"]==k[0] for p in V)});import collections;print("RES jours",collections.Counter(k[1] for k in R),collections.Counter(R.values()))
