import json,collections
d=json.load(open('site/sorare-data.json'));print("SET",d["set"]);C=[c for c in d["cards"] if c["r"]=="common"]
print(len(d["cards"]),collections.Counter((c["ed"],c["pow"]) for c in C));print("joueurs du set hors 4 championnats",collections.Counter(p["lg"] for p in d["players"] if p["s"] in {c["p"] for c in C}))
for p in d["players"]:
    if p["n"] in("António Silva","Arda Güler","Zeno Debast"):print(p["n"],p["price"],p.get("moy"))
print("avec moyenne",sum("moy" in p for p in d["players"]),[ (p["n"],p["moy"]) for p in d["players"] if "moy" in p][:6])
