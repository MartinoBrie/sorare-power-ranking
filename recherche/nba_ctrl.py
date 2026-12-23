import json,re,io,urllib.request,datetime as D,sys;sys.path.insert(0,".")
from modele.nba import ST,W
B=json.load(open("cache/nba.json"));e=[]
for g,L in B["feuilles"].items():
    for x in L:
        if x[4] and x[16] is not None:e.append(abs(x[4]-sum((x[16+i] or 0)*W[k] for i,k in enumerate(ST))-(x[23] or 0)-(x[24] or 0)))
e.sort();print("RES projection Sorare recalculée : écart médian",e[len(e)//2],"95 %",e[int(.95*len(e))],len(e))
N=json.load(open("sortie/nba.json"));by={p["n"].lower():p for p in N["players"]}
now=D.datetime.now(D.timezone.utc)
for p in sorted((p for p in N["players"] if p["games"]),key=lambda p:-p["games"][0]["e"])[:14]:g=p["games"][0];print("RES T",p["n"],p["club"],g["date"][5:16],"e",g["e"],"Sorare",g["so"],"L10",p["l10"],"★",p["et"],"min",g["mi"],"/",g["mh"],g["c"],"absents",g["ab"],p.get("bl"))
for p in sorted((p for p in N["players"] if p["games"] and p["games"][0]["e"]>12),key=lambda p:-(p["games"][0]["mi"]-p["games"][0]["mh"]))[:12]:g=p["games"][0];print("RES M+",p["n"],p["club"],"e",g["e"],"Sorare",g["so"],"L10",p["l10"],"min",g["mi"],"/",g["mh"],"absents",g["ab"],p.get("bl"))
print("RES somme minutes par équipe",[round(sum(p["games"][0]["mi"] for p in N["players"] if p["games"] and p["cs"]==c["s"])) for c in N["clubs"]][:30])
print("RES clubs",[(c["n"],c["games"][0]["opp"],c["games"][0]["x"]) for c in N["clubs"][:6]])

from modele import blesses
R,h=blesses.lire({p["s"]:p["n"] for p in N["players"]});print("RES rapport",h,len(R));P={p["s"]:p for p in N["players"]};c={}
for (s,j),v in R.items():
    p=P[s];g=next((g for g in p["games"] if D.datetime.fromisoformat(g["date"].replace("Z","+00:00")).astimezone(blesses.ET).date().isoformat()==j),None)
    o="pas de match" if not g else "absent" if g.get("out") else "joue";c[(v,o)]=c.get((v,o),0)+1
    if o=="joue" and v in("OUT","DOUBTFUL","QUESTIONABLE") or o=="absent" and v not in("OUT","DOUBTFUL"):print("RES R",p["n"],v,o,g["e"],p.get("bl"))
print("RES croisement",c)
