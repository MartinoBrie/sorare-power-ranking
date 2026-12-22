"""xG et xA par joueur et par match (Bzzoiro Sports Data) : 4 championnats et coupes d'Europe.
Les données brutes restent dans le cache : seuls nos calculs sont mis en ligne."""
import json, os, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
CACHE, URL, DEBUT = "cache/bz2.json", "https://sports.bzzoiro.com/api/v2", "2025-07-20"
LIGUES = {("premier league", "england"), ("la liga", "spain"), ("bundesliga", "germany"), ("ligue 1", "france")}
COUPES = ("champions league", "europa league", "conference league")
CHAMPS = ("player_id", "team_id", "minutes_played", "goals", "goal_assist", "total_shots", "shots_on_target", "key_pass", "expected_goals", "expected_assists")
PLUS = ("touches", "accurate_pass", "total_pass", "accurate_long_balls", "accurate_cross", "total_cross", "won_contest", "duel_won", "duel_lost", "aerial_won", "won_tackle", "total_clearance", "interception", "ball_recovery", "possession_lost", "was_fouled", "fouls", "big_chance_created", "big_chance_missed", "expected_goals_on_target", "outfielder_block", "accurate_opposition_half_passes", "progressive_ball_carries_count", "saves", "goals_prevented", "rating", "market_value_eur")

def appel(chemin, **q):
    r = urllib.request.Request(URL + chemin + ("?" + urllib.parse.urlencode(q) if q else ""), headers={"Authorization": "Token " + os.environ["BZZOIRO_API_KEY"].strip(), "Accept": "application/json", "User-Agent": "sorare-power-ranking/1.0"})
    for i in range(5):
        try:
            with urllib.request.urlopen(r, timeout=40) as f: return json.load(f)
        except urllib.error.HTTPError as e:
            t = e.read()[:200].decode("utf8", "replace")
            if e.code in (429, 500, 502, 503, 504) and "taster_exhausted" not in t and i < 4: time.sleep(2 * (i + 1)); continue
            raise RuntimeError("Bzzoiro %s sur %s : %s" % (e.code, chemin, t)) from None
        except (urllib.error.URLError, TimeoutError):
            if i == 4: raise RuntimeError("Bzzoiro injoignable") from None
            time.sleep(2 * (i + 1))

def pages(chemin, **q):
    L = []
    while True:
        r = appel(chemin, limit=200, offset=len(L), **q); L += r["results"]
        if not r.get("next") or not r["results"]: return L

def suivie(l):
    n, p = str(l["name"]).lower(), str(l.get("country")).lower()
    return not l.get("is_women") and ((n, p) in LIGUES or (p in ("europe", "world", "international") and any(c in n for c in COUPES) and "uefa" in n + " uefa"))

def charger(maxi=3600):
    """Complète le cache et le renvoie ; n'appelle que les matchs manquants."""
    C = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    if not os.environ.get("BZZOIRO_API_KEY", "").strip(): print("  xG : pas de clé, cache seul :", len(C), "matchs"); return C
    try:
        L = [l for l in pages("/leagues/") if suivie(l)]; print("  xG, compétitions :", ", ".join(l["name"] for l in L)); faire = []
        for l in L:
            for e in pages("/events/", league_id=l["id"], status="finished", date_from=DEBUT, date_to=time.strftime("%Y-%m-%d", time.gmtime())):
                if str(e["id"]) not in C and e.get("home_score") is not None: faire.append((e, l["id"]))
        faire.sort(key=lambda x: x[0]["event_date"], reverse=True); print("  xG, matchs à charger :", len(faire)); recent = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 5 * 86400))
        stop = []
        def un(x):
            if stop: return "quota du jour épuisé"
            e, lid = x
            try: s = appel("/events/%s/player-stats/" % e["id"])["player_stats"]
            except RuntimeError as z:
                if "exhausted" in str(z): stop.append(1)
                return str(z)
            s = [[p.get(c) for c in CHAMPS + PLUS] for p in s if p.get("minutes_played")]
            if s or e["event_date"][:10] < recent: C[str(e["id"])] = {"l": lid, "d": e["event_date"], "h": e["home_team_id"], "a": e["away_team_id"], "gh": e["home_score"], "ga": e["away_score"], "s": s}
        with ThreadPoolExecutor(5) as T: err = [z for z in T.map(un, faire[:maxi]) if z]
        if err: print("  xG, erreurs :", len(err), err[0])
    except (RuntimeError, KeyError) as e: print("  xG : collecte interrompue,", repr(e)[:200])
    os.makedirs("cache", exist_ok=True); json.dump(C, open(CACHE, "w")); return C

def relier(d, C):
    """Ajoute xgb et xab à d. Équipes reconnues par leurs scores, joueurs par leur feuille de stats match après match."""
    d = d.copy(); d["xgb"], d["xab"] = np.nan, np.nan
    E = pd.DataFrame([{"ev": k, "jour": pd.Timestamp(v["d"]).date(), "h": v["h"], "a": v["a"], "gh": v["gh"], "gc": v["ga"]} for k, v in C.items() if v["s"]])
    if E.empty: return d
    x = d[(d.minsPlayed > 0) & d.club & (d.comp != "friendlies")].copy(); x["jour"] = x.date.dt.date
    m = x.drop_duplicates("gid"); dom = m.dom == 1
    G = pd.DataFrame({"gid": m.gid, "jour": m.jour, "hs": np.where(dom, m["eq"], m["adv"]), "as_": np.where(dom, m["adv"], m["eq"]), "gh": np.where(dom, m.gf, m.ga), "gc": np.where(dom, m.ga, m.gf)})
    v = G.merge(E, on=["jour", "gh", "gc"]); v = pd.concat([v[["hs", "h"]].set_axis(["eq", "t"], axis=1), v[["as_", "a"]].set_axis(["eq", "t"], axis=1)]).value_counts().reset_index(name="n")
    v = v[v.n >= 3].drop_duplicates("eq").drop_duplicates("t"); eq = v.set_index("eq").t
    G["h"], G["a"] = G.hs.map(eq), G.as_.map(eq); g = G.dropna(subset=["h", "a"]).merge(E, on=["jour", "h", "a"]).drop_duplicates("gid"); ev = g.set_index("gid").ev
    B = pd.DataFrame([[k] + p for k, w in C.items() for p in w["s"]], columns=["ev"] + list(CHAMPS + PLUS)); B["t"] = B.team_id
    x["ev"], x["t"] = x.gid.map(ev), x["eq"].map(eq); x = x.dropna(subset=["ev", "t"]).drop_duplicates(["slug", "gid"])
    z = x[["slug", "gid", "ev", "t", "minsPlayed", "goals", "goalAssist", "totalScoringAtt", "ontargetScoringAtt"]].merge(B, on=["ev", "t"], suffixes=("", "_b"))
    z["ok"] = ((z.minsPlayed - z.minutes_played).abs() <= 2) & (z.goals == z.goals_b.fillna(0)) & (z.totalScoringAtt == z.total_shots.fillna(0)) & (z.ontargetScoringAtt == z.shots_on_target.fillna(0))
    n = x.groupby("slug").size(); r = z.groupby(["slug", "player_id"]).ok.sum().reset_index(); r = r[r.ok > 0].sort_values("ok", ascending=False)
    r["part"] = r.ok / r.slug.map(n); r["second"] = r.groupby("slug").ok.shift(-1).fillna(0)
    r = r.drop_duplicates("slug").drop_duplicates("player_id"); r = r[(r.part >= .5) & (r.ok - r.second >= np.minimum(2, r.slug.map(n)))]
    k = z.merge(r[["slug", "player_id"]], on=["slug", "player_id"]).drop_duplicates(["slug", "gid"])
    # une case vide veut dire zéro s'il n'y a eu ni tir ni passe clé, sinon la donnée manque
    k["xgb"] = k.expected_goals.astype(float).where(k.expected_goals.notna() | (k.total_shots.fillna(0) > 0), 0.0)
    k["xab"] = k.expected_assists.astype(float).where(k.expected_assists.notna() | (k.key_pass.fillna(0) > 0), 0.0)
    i = pd.MultiIndex.from_frame(d[["slug", "gid"]]); k = k.set_index(["slug", "gid"])
    d["xgb"], d["xab"] = k.xgb.reindex(i).values, k.xab.reindex(i).values
    X = k[[*PLUS]].astype(float).reindex(i)
    for c in PLUS: d["b_" + c] = X[c].values
    # certains détails ne sont pas relevés dans tous les matchs : une colonne à zéro pour tout le match veut dire « inconnu »
    for c in ("accurate_opposition_half_passes", "progressive_ball_carries_count", "touches"): d.loc[d.groupby("gid")["b_" + c].transform("max") == 0, "b_" + c] = np.nan
    j = (d.minsPlayed > 0) & d.prim & (d.date > DEBUT)
    print("  xG : équipes reliées", len(eq), "| matchs", len(ev), "| joueurs", len(r), "sur", len(n), "| concordance moyenne", r.part.mean().round(3))
    print("  part des matchs avec xG :", {c: round(float(t.xgb.notna().mean()), 3) for c, t in d[j & d.comp.isin(["premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr", "uefa-champions-league", "uefa-europa-league"])].groupby("comp")})
    return d
