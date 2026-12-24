"""Mode In-Season (Arenas En saison) : gameweeks ouvertes par championnat, heure limite, et bonus d'équipe officiels, lus dans Sorare."""
import json, os, time
from datetime import datetime
PRO = {"england": "premier-league-gb-eng", "france": "ligue-1-fr", "spain": "laliga-es", "germany": "bundesliga-de"}; F = "cache/arene.json"
ts = lambda x: round(datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp())
LB = "query($s:String!){so5{so5Leaderboard(slug:$s){cutOffDate teamsCap engineConfiguration{averageScores sameActiveClub captain scarcity}}}}"


def lire(api, force=False):
    "garde la dernière lecture si elle a moins de trois heures ou si Sorare ne répond pas"
    v = json.load(open(F)) if os.path.exists(F) else {}; t = time.time()
    if v and not force and all("n" in x for L in v["gw"].values() for x in L) and t - v.get("lu", 0) < 3 * 3600: return v
    try:
        N = api('query{so5{so5Fixtures(sport:FOOTBALL,first:20,aasmStates:["opened","started","preparing"]){nodes{slug gameWeek seasonGameWeek startDate endDate}}}}')["so5"]["so5Fixtures"]["nodes"]; gw, conf = {}, dict(v.get("conf", {}))
        for f in sorted(N, key=lambda f: f["gameWeek"])[:7]:
            for k, lg in PRO.items():
                for r in ("limited", "rare"):
                    if r == "rare" and "rare" in conf and conf["rare"].get("lu", 0) > t - 86400: continue
                    try: b = api(LB, s="%s-seasonal-%s-in_season_%s_%s" % (f["slug"], k, k, r))["so5"]["so5Leaderboard"]
                    except (Exception, SystemExit): break          # pas de compétition pour ce championnat cette fois-ci
                    c = b["engineConfiguration"]; a, m = c.get("averageScores") or {}, c.get("sameActiveClub") or {}
                    conf[r] = {"max": a.get("max"), "cap": a.get("bonus", 0), "n": (m.get("number_players_per_club") or {}).get("max"), "club": m.get("bonus", 0), "sc": (c.get("scarcity") or {}).get(r, 0), "eq": b["teamsCap"], "lu": round(t)}
                    if r == "limited": gw.setdefault(lg, []).append({"g": f["gameWeek"], "n": f["seasonGameWeek"], "d": ts(f["startDate"]), "c": ts(b["cutOffDate"]), "f": ts(f["endDate"])})
        if gw: v = {"lu": round(t), "gw": gw, "conf": conf}; os.makedirs("cache", exist_ok=True); json.dump(v, open(F, "w"))
        print("  In-Season :", {k: [x["n"] for x in L] for k, L in gw.items()}, conf)
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt): raise
        print("  In-Season : lecture impossible, on garde la dernière :", str(e)[:200])
    return v
