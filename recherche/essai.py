import json, os, collections as C, pandas as pd
h = json.load(open("cache/histo2.json"))
L = []
for p in h:
    for s in p["scores"]:
        if not s or not s.get("footballGame"): continue
        g, st = s["footballGame"], s["anyPlayerGameStats"] or {}
        dom = (st.get("anyTeam") or {}).get("slug") == (g["homeTeam"] or {}).get("slug")
        a, b = (g["homeStats"], g["awayStats"]) if dom else (g["awayStats"], g["homeStats"])
        L.append({"j": p["slug"], "pos": s["positionTyped"], "date": g["date"], "comp": g["competition"]["slug"], "score": s["score"],
                  "aa": s["allAroundScore"], "dec": (s["decisiveScore"] or {}).get("totalScore"), "proj": s["projectedScore"], "ver": s["scoringVersion"],
                  "cs_odds": (a or {}).get("cleanSheetOdds"), "win": (a or {}).get("winOddsBasisPoints"), **{k: v for k, v in st.items() if k != "anyTeam"}})
d = pd.DataFrame(L)
pd.set_option("display.width", 220, "display.max_columns", 60, "display.max_rows", 200)
print(d.shape, d.date.min(), d.date.max())
print(d.comp.value_counts().head(15))
pl = d[d.comp == "premier-league-gb-eng"]; q = pl[pl.minsPlayed.fillna(0) > 0]
print("PL joués", len(q), "titulaires", int((q.gameStarted == 1).sum()), q.date.min())
print("versions", q.ver.value_counts().to_dict(), "| décisif", q.dec.round().value_counts().to_dict())
print("cotes historiques", q.cs_odds.notna().mean(), q.win.notna().mean(), "| projection>0", (q.proj > 0).mean())
print(q.isna().mean().round(2).to_dict())
t = q[q.gameStarted == 1]
print(t.groupby("pos")[["score", "aa", "dec", "goals", "goalAssist", "minsPlayed", "bigChanceCreated", "totalScoringAtt"]].mean().round(2))
print(t.assign(m=t.date.str[:7]).groupby("m").agg(n=("score", "size"), cotes=("cs_odds", lambda x: x.notna().mean()), proj=("proj", lambda x: (x > 0).mean()), ver=("ver", "max")).round(2))
print("optaId", [(p["slug"], p["optaId"]) for p in h[:6]], sum(bool(p["optaId"]) for p in h))
print("statut", d.get("scoreStatus"))
for f in ("e0_2627.csv", "e0_2526.csv"):
    x = pd.read_csv("cache/" + f, encoding="utf-8-sig"); print(f, len(x), "HxG" in x)
