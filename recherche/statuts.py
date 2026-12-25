import sys,os,json,gzip;sys.path.insert(0,".")
import supa,sorare_collecte as S
from modele import blesses
D=json.loads(gzip.decompress(supa.req(supa.BASE+"/storage/v1/object/donnees/commun/nba.gz",h=supa.service(),brut=True)))
print("RES site : genere",D["genere"],"rapport",D["rapport"])
api=S.Api(os.environ["SORARE_API_KEY"].strip());noms={p["s"]:p["n"] for p in D["players"]}
V=[p for p in D["players"] if any(x in p["n"] for x in("Morant","Draymond","Stephen Curry"))]
for p in V:
    print("RES site",p["n"],{k:v for k,v in p.items() if k in("bl","ret","inj","b")},json.dumps([{k:g.get(k) for k in("date","e","out","inc","pb")} for g in p["games"][:3]]))
    try:print("RES sorare",p["n"],json.dumps(api("query($s:String!){anyPlayer(slug:$s){activeInjuries{kind status expectedEndDate startDate}}}",s=p["s"])))
    except BaseException as e:print("RES sorare",str(e)[:200])

import collections
print("RES prochains",collections.Counter("out" if g.get("out") else "inc" if g.get("inc") else "pb" if g.get("pb") else "ok" for p in D["players"] for g in p["games"][:1]))
o=[p["n"] for p in D["players"] if p.get("bl") and p["bl"][1] in("OUT","DOUBTFUL","OFS") and p["games"] and p["games"][0]["date"]<(p["bl"][2] or "9") and not p["games"][0].get("out")]
print("RES encore proposés malgré OUT",len(o),o[:12])
