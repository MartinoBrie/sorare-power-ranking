import json,sys,collections
D=json.load(open("site/sorare-data.json"));G=("premier-league-gb-eng","laliga-es","bundesliga-de","ligue-1-fr");P=[p for p in D["players"] if p["lg"] in G];by={p["s"]:p for p in P}
f=lambda c:sum(1 for p in P if c(p));print("RES",sys.argv[1],"joueurs",len(D["players"]),"4 champ.",len(P),"avec match",f(lambda p:p["games"]),"avec prévision",f(lambda p:p["games"] and p["games"][0].get("m")),"avec titulaire",f(lambda p:any(g.get("start") is not None for g in p["games"])),"absents",f(lambda p:p.get("abs")),"officiel",f(lambda p:any(g.get("of") for g in p["games"])),"prix",f(lambda p:any(v for r in p["price"].values() for v in r.values())),"maj",{k:int(v) for k,v in D["maj"].items()})
if sys.argv[1]=="nuit":
    E=collections.defaultdict(list)
    for p in P:
        for g in p["games"][:1]:
            if g.get("start") is not None:E[p["club"]].append((g["start"],p["n"],p["pos"][:3],g["opp"],g["cp"],p.get("abs"),g.get("xi")))
    for c in ("PSG","Lille","Bayern München","Barcelona","Strasbourg","Arsenal","Real Madrid"):
        t=sorted(E.get(c,[]),key=lambda x:-x[0]);print("RES XI",c,"total",sum(x[0] for x in t),t[0][3:5] if t else "","|",", ".join("%s %s %d%s%s"%(x[2],x[1],x[0]," ABS" if x[5] else "",{1:"+",0:"-"}.get(x[6],"")) for x in t[:20]))
    A=[(a[0],p["price"][r][k],p["n"],p["club"],r,k,next((g["m"][p["pos"]]["e"] for g in p["games"] if g.get("m") and p["pos"] in g["m"]),0),[by[s]["n"] for s in a[2] if s in by]) for p in P for r,v in (p.get("aff") or {}).items() for k,a in v.items() if a[1]]
    print("RES affaires",len(A));[print("RES AFF",x) for x in sorted(A,key=lambda x:x[1]/x[0])[:25]]
    x=[(p["n"],g["start"],g["xi"]) for p in P for g in p["games"][:1] if g.get("xi") is not None];print("RES accord avec Bzzoiro",len(x),"dans leur onze : notre moyenne",sum(a[1] for a in x if a[2])/max(1,sum(a[2] for a in x)),"hors onze",sum(a[1] for a in x if not a[2])/max(1,sum(1-a[2] for a in x)))
