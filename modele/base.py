"""Charge et relie les données : Sorare (scores, cotes) + FPL Core Insights (xG, xA par match)."""
import json, glob, os, unicodedata, numpy as np, pandas as pd
FPL = "fplci/data"
def norm(s):
    s = unicodedata.normalize("NFKD", str(s).replace("ø", "o").replace("Ø", "O").replace("ß", "ss").replace("đ", "d").replace("ł", "l"))
    return "".join(c if c.isalnum() else " " for c in s if not unicodedata.combining(c)).lower().split()

def sorare(chemin="cache/histo2.json"):
    L = []
    for p in json.load(open(chemin)):
        cle, slug = p.get("cle", p["slug"]), p["slug"]
        for s in p["scores"]:
            g, st = s["footballGame"], s["anyPlayerGameStats"] or {}
            eq, h, a = (st.get("anyTeam") or {}).get("slug"), (g["homeTeam"] or {}).get("slug"), (g["awayTeam"] or {}).get("slug")
            dom = eq == h
            if eq not in (h, a): continue
            m, o = (g["homeStats"], g["awayStats"]) if dom else (g["awayStats"], g["homeStats"])
            m, o = m or {}, o or {}
            L.append({"j": cle, "slug": slug, "prim": p.get("prim", True), "banc": st.get("minsPlayed") is not None, "club": (st.get("anyTeam") or {}).get("__typename", "Club") == "Club", "nom": p["displayName"], "pos": s["positionTyped"], "gid": g["id"], "date": g["date"], "comp": g["competition"]["slug"],
                      "eq": eq, "adv": a if dom else h, "dom": int(dom), "gf": g["homeGoals"] if dom else g["awayGoals"], "ga": g["awayGoals"] if dom else g["homeGoals"],
                      "score": s["score"], "aa": s["allAroundScore"], "dec": (s["decisiveScore"] or {}).get("totalScore"), "proj": s["projectedScore"],
                      "cs": m.get("cleanSheetOdds"), "csa": o.get("cleanSheetOdds"), "w": m.get("winOddsBasisPoints"), "n": m.get("drawOddsBasisPoints"), "l": m.get("loseOddsBasisPoints"),
                      **{k: v for k, v in st.items() if k != "anyTeam"}})
    d = pd.DataFrame(L)
    d["date"] = pd.to_datetime(d.date, utc=True)
    num = ["minsPlayed", "gameStarted", "goals", "goalAssist", "penaltyWon", "assistPenaltyWon", "clearanceOffLine", "lastManTackle", "penaltyConceded", "ownGoals", "redCard",
           "errorLeadToGoal", "goalsConceded", "saves", "bigChanceCreated", "bigChanceMissed", "totalScoringAtt", "ontargetScoringAtt", "penaltyTaken", "setPieceTaken", "cleanSheet60"]
    d[num] = d[num].fillna(0)
    return d.sort_values("date").reset_index(drop=True)

def fpl():
    P, M = [], []
    for s in ("2025-2026", "2026-2027"):
        pl = pd.read_csv(f"{FPL}/{s}/players.csv").drop_duplicates("player_id").set_index("player_id")
        tm = pd.read_csv(f"{FPL}/{s}/teams.csv").drop_duplicates("code").set_index("code")["name"]
        for g in sorted(glob.glob(f"{FPL}/{s}/By Tournament/Premier League/GW*")):
            if not os.path.exists(g + "/playermatchstats.csv"): continue
            m = pd.read_csv(g + "/matches.csv"); m = m[m.finished.astype(str).str.lower().isin(["true", "1"])].drop_duplicates("match_id").copy()
            if m.empty: continue
            m["gw"], m["saison"] = int(g.split("GW")[-1]), s
            m = m[["gw", "saison", "match_id", "kickoff_time", "home_team", "away_team", "home_score", "away_score", "home_expected_goals_xg", "away_expected_goals_xg"]]
            m["hn"], m["an"] = m.home_team.map(tm), m.away_team.map(tm); M.append(m)
            x = pd.read_csv(g + "/playermatchstats.csv").drop_duplicates(["player_id", "match_id"])
            x["gwj"] = int(g.split("GW")[-1])
            pg = g.replace("By Tournament/Premier League", "By Gameweek") + "/playerstats.csv"
            if os.path.exists(pg):
                c = pd.read_csv(pg).drop_duplicates("id").set_index("id"); x["prix"] = x.player_id.map(c.now_cost); x["pen"] = x.player_id.map(c.penalties_order); x["cpa"] = x.player_id.map(c.corners_and_indirect_freekicks_order)
            else: x["prix"] = x["pen"] = x["cpa"] = np.nan
            x = x[["prix", "pen", "cpa", "gwj", "player_id", "match_id", "minutes_played", "goals", "assists", "xg", "xa", "total_shots", "touches_opposition_box", "chances_created", "penalties_scored", "penalties_missed"]].merge(m, on="match_id")
            for c in ("player_code", "first_name", "second_name", "web_name", "position"): x[c] = x.player_id.map(pl[c])
            P.append(x)
    p, m = pd.concat(P, ignore_index=True), pd.concat(M, ignore_index=True)
    for t in (p, m): t["jour"] = pd.to_datetime(t.kickoff_time, utc=True, format="mixed").dt.date
    p[["xg", "xa"]] = p[["xg", "xa"]].fillna(0)
    return p[p.minutes_played > 0], m

def relier(d, p):
    """Un joueur est reconnu par ses minutes match après match, le nom départage."""
    a = d[(d.comp == "premier-league-gb-eng") & (d.minsPlayed > 0) & d.prim][["slug", "nom", "date", "minsPlayed", "gf", "ga", "dom", "goals"]].copy()
    a = a.rename(columns={"slug": "j"}); a["jour"] = a.date.dt.date
    b = p[["player_code", "first_name", "second_name", "web_name", "jour", "minutes_played", "home_score", "away_score", "goals"]].rename(columns={"goals": "g2"})
    x = a.merge(b, on="jour")
    x = x[((x.home_score == np.where(x.dom == 1, x.gf, x.ga)) & (x.away_score == np.where(x.dom == 1, x.ga, x.gf)))]
    x["ok"] = ((x.minsPlayed - x.minutes_played).abs() <= 1) & (x.goals == x.g2)
    r = x.groupby(["j", "nom", "player_code", "first_name", "second_name", "web_name"]).ok.agg(["sum", "size"]).reset_index()
    r["nomc"] = [len(set(norm(n)) & set(norm(f"{f} {s} {w}"))) for n, f, s, w in zip(r.nom, r.first_name, r.second_name, r.web_name)]
    r["note"] = r["sum"] / r["size"] + r.nomc + 0.01 * r["sum"]
    r = r[(r.nomc > 0) | ((r["sum"] >= 8) & (r["sum"] / r["size"] > .9))].sort_values("note", ascending=False)
    return r.drop_duplicates("j").drop_duplicates("player_code").rename(columns={"j": "slug"})

def chances():
    """Disponibilité annoncée par la Fantasy Premier League à la fin de chaque journée (pour la suivante)."""
    L = []
    for s in ("2025-2026", "2026-2027"):
        pl = pd.read_csv(f"{FPL}/{s}/players.csv").drop_duplicates("player_id").set_index("player_id").player_code
        for g in glob.glob(f"{FPL}/{s}/By Gameweek/GW*/playerstats.csv"):
            c = pd.read_csv(g)[["id", "status", "chance_of_playing_next_round"]].drop_duplicates("id")
            L.append(pd.DataFrame({"player_code": c.id.map(pl), "saison": s, "gw": int(g.split("/GW")[-1].split("/")[0]) + 1, "chance": dispo(c.status, c.chance_of_playing_next_round)}))
    return pd.concat(L, ignore_index=True).dropna(subset=["player_code"]).drop_duplicates(["player_code", "saison", "gw"])

def dispo(statut, chance):
    """100 % quand rien n'est signalé ; 0 % si blessé, suspendu ou parti sans pourcentage."""
    return np.where(pd.notna(chance), pd.to_numeric(chance, errors="coerce"), np.where(pd.Series(statut).isin(["a", "d"]), 100.0, 0.0))
