"""xG et xA par joueur et par match (Bzzoiro Sports Data) : 4 championnats et coupes d'Europe.
Les données brutes restent dans le cache : seuls nos calculs sont mis en ligne."""
import calendar, json, os, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
EVTS = "cache/bz_ev.json"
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
        EV = json.load(open(EVTS)) if os.path.exists(EVTS) else {}; depuis = max((v[1][:10] for v in EV.values()), default=""); depuis = time.strftime("%Y-%m-%d", time.gmtime(time.mktime(time.strptime(depuis, "%Y-%m-%d")) - 14 * 86400)) if depuis and C else DEBUT
        L = [l for l in pages("/leagues/") if suivie(l)]; print("  xG, compétitions :", ", ".join(l["name"] for l in L)); faire = []
        for l in L:
            for e in pages("/events/", league_id=l["id"], status="finished", date_from=depuis, date_to=time.strftime("%Y-%m-%d", time.gmtime())):
                EV[str(e["id"])] = [l["id"], e["event_date"], e["home_team_id"], e["away_team_id"], (e.get("home_coach") or {}).get("name"), (e.get("away_coach") or {}).get("name")]
                if str(e["id"]) not in C and e.get("home_score") is not None: faire.append((e, l["id"]))
        os.makedirs("cache", exist_ok=True); json.dump(EV, open(EVTS, "w")); json.dump([l["id"] for l in L], open("cache/bz_ligues.json", "w"))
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
    d = d.copy(); d["xgb"], d["xab"], d["ev"], d["bt"], d["bp"] = np.nan, np.nan, None, np.nan, np.nan
    E = pd.DataFrame([{"ev": k, "jour": pd.Timestamp(v["d"]).date(), "h": v["h"], "a": v["a"], "gh": v["gh"], "gc": v["ga"]} for k, v in C.items() if v["s"]])
    if E.empty: return d
    x = d[(d.minsPlayed > 0) & d.club & (d.comp != "friendlies")].copy(); x["jour"] = x.date.dt.date
    m = x.drop_duplicates("gid"); dom = m.dom == 1
    G = pd.DataFrame({"gid": m.gid, "jour": m.jour, "hs": np.where(dom, m["eq"], m["adv"]), "as_": np.where(dom, m["adv"], m["eq"]), "gh": np.where(dom, m.gf, m.ga), "gc": np.where(dom, m.ga, m.gf)})
    v = G.merge(E, on=["jour", "gh", "gc"]); v = pd.concat([v[["hs", "h"]].set_axis(["eq", "t"], axis=1), v[["as_", "a"]].set_axis(["eq", "t"], axis=1)]).value_counts().reset_index(name="n")
    v = v[v.n >= 3].drop_duplicates("eq").drop_duplicates("t"); eq = v.set_index("eq").t
    G["h"], G["a"] = G.hs.map(eq), G.as_.map(eq); g = G.dropna(subset=["h", "a"]).merge(E, on=["jour", "h", "a"]).drop_duplicates("gid"); ev = g.set_index("gid").ev
    B = pd.DataFrame([[k] + p for k, w in C.items() for p in w["s"]], columns=["ev"] + list(CHAMPS + PLUS)); B["t"] = B.team_id
    d["ev"], d["bt"] = d.gid.map(ev), d["eq"].map(eq)   # match et équipe chez Bzzoiro
    x["ev"], x["t"] = x.gid.map(ev), x["eq"].map(eq); x = x.dropna(subset=["ev", "t"]).drop_duplicates(["slug", "gid"])
    z = x[["slug", "gid", "ev", "t", "minsPlayed", "goals", "goalAssist", "totalScoringAtt", "ontargetScoringAtt"]].merge(B, on=["ev", "t"], suffixes=("", "_b"))
    z["ok"] = ((z.minsPlayed - z.minutes_played).abs() <= 2) & (z.goals == z.goals_b.fillna(0)) & (z.totalScoringAtt == z.total_shots.fillna(0)) & (z.ontargetScoringAtt == z.shots_on_target.fillna(0))
    n = x.groupby("slug").size(); r = z.groupby(["slug", "player_id"]).ok.sum().reset_index(); r = r[r.ok > 0].sort_values("ok", ascending=False)
    r["part"] = r.ok / r.slug.map(n); r["second"] = r.groupby("slug").ok.shift(-1).fillna(0)
    r = r.drop_duplicates("slug").drop_duplicates("player_id"); r = r[(r.part >= .5) & (r.ok - r.second >= np.minimum(2, r.slug.map(n)))]
    d["bp"] = d.slug.map(r.set_index("slug").player_id)
    k = z.merge(r[["slug", "player_id"]], on=["slug", "player_id"]).drop_duplicates(["slug", "gid"])
    # une case vide veut dire zéro s'il n'y a eu ni tir ni passe clé, sinon la donnée manque
    k["xgb"] = k.expected_goals.astype(float).where(k.expected_goals.notna() | (k.total_shots.fillna(0) > 0), 0.0)
    k["xab"] = k.expected_assists.astype(float).where(k.expected_assists.notna() | (k.key_pass.fillna(0) > 0), 0.0)
    i = pd.MultiIndex.from_frame(d[["slug", "gid"]]); k = k.set_index(["slug", "gid"])
    d["xgb"], d["xab"] = k.xgb.reindex(i).values, k.xab.reindex(i).values
    d["b_market_value_eur"] = k.market_value_eur.astype(float).reindex(i).values
    j = (d.minsPlayed > 0) & d.prim & (d.date > DEBUT)
    print("  xG : équipes reliées", len(eq), "| matchs", len(ev), "| joueurs", len(r), "sur", len(n), "| concordance moyenne", r.part.mean().round(3))
    print("  part des matchs avec xG :", {c: round(float(t.xgb.notna().mean()), 3) for c, t in d[j & d.comp.isin(["premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr", "uefa-champions-league", "uefa-europa-league"])].groupby("comp")})
    return d


def entraineurs(d):
    """Nom de l'entraîneur de chaque équipe à chaque match."""
    try: EV = json.load(open(EVTS))
    except (OSError, ValueError): return None
    return [None if e is None or str(e) not in EV else EV[str(e)][4] if EV[str(e)][2] == b else EV[str(e)][5] for e, b in zip(d.ev, d.bt)]

def prochains(equipes, joueurs, jours=11):
    """Compos probables ou officielles et absents des matchs à venir. equipes : {id Bzzoiro: slug}, joueurs : {id Bzzoiro: slug}.
    Une compo est relue toutes les 5 h, et à chaque passage dans les 100 minutes avant le match (compo officielle)."""
    F = "cache/bz_compos.json"; t = time.time(); V = json.load(open(F)) if os.path.exists(F) else {}
    quand = lambda e: calendar.timegm(time.strptime(e["event_date"][:19], "%Y-%m-%dT%H:%M:%S")); V = {k: v for k, v in V.items() if v["q"] > t - 86400}
    if os.environ.get("BZZOIRO_API_KEY", "").strip():
        try: ligues = json.load(open("cache/bz_ligues.json"))
        except (OSError, ValueError): ligues = [1, 3, 5, 6]
        try:
            U = [e for l in ligues for e in pages("/events/", league_id=l, status="upcoming", date_from=time.strftime("%Y-%m-%d", time.gmtime(t)), date_to=time.strftime("%Y-%m-%d", time.gmtime(t + jours * 86400)))]
            U = sorted((e for e in U if e["home_team_id"] in equipes or e["away_team_id"] in equipes), key=quand); U = [e for e in U if t - V.get(str(e["id"]), {"t": 0})["t"] > 5 * 3600 or -600 < quand(e) - t < 6000]
            for e in U:
                r = appel("/events/%s/lineups/" % e["id"]); ab = r.get("unavailable_players"); X = []
                for c in ("home", "away"):
                    f = (r.get("lineups") or {}).get(c) or {}; X.append([e[c + "_team_id"], (e.get(c + "_coach") or {}).get("name"), [p.get("id") for p in f.get("players") or []], [[p.get("id"), p.get("status") or "", p.get("reason") or ""] for p in (ab.get(c) or [] if isinstance(ab, dict) else [])]])
                V[str(e["id"])] = {"t": t, "q": quand(e), "d": e["event_date"], "s": r.get("lineup_status"), "x": X}
            print("  compos lues :", len(U))
        except (RuntimeError, KeyError) as e: print("  compos : on garde les dernières connues,", repr(e)[:160])
        json.dump(V, open(F, "w"))
    R = [{"eq": equipes[q], "date": v["d"], "statut": v["s"], "coach": co, "nxi": len(xi), "xi": [joueurs[p] for p in xi if p in joueurs], "abs": {joueurs[p]: [a, b] for p, a, b in ab if p in joueurs}} for v in V.values() if v["q"] > t - 7200 for q, co, xi, ab in v["x"] if q in equipes]
    print("  compos :", len(R), "équipes |", {k: sum(x["statut"] == k for x in R) for k in {x["statut"] for x in R}}, "| absents :", sum(len(x["abs"]) for x in R)); return R
