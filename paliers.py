"""Les vrais paliers de Sorare, lus en direct : Arcade foot et NBA, et Pro championnat par championnat. Données publiques d'un profil qui joue."""
import json, os
PROFIL = "martinobrie"
PRO = {"seasonal-england": "premier-league-gb-eng", "seasonal-france": "ligue-1-fr", "seasonal-spain": "laliga-es", "seasonal-germany": "bundesliga-de"}
def _pas(b):
    t = [int(x["target"]) for x in sorted((b or {}).get("steps") or [], key=lambda x: x["level"])]
    return t if len(t) >= 3 and all(50 < v < 900 for v in t) and t == sorted(t) else None
def lire(api, sport):
    "renvoie les paliers connus ; garde les derniers lus si Sorare ne répond pas"
    f = "cache/paliers_%s.json" % sport; vieux = json.load(open(f)) if os.path.exists(f) else {}; r = {}
    try:
        u = api("query($s:String!){user(slug:$s){setBoard(sport:%s,mode:CAREER){steps{level target}}}}" % ("NBA" if sport == "nba" else "FOOTBALL"), s=PROFIL)["user"]; t = _pas(u["setBoard"])
        if t: r["nba" if sport == "nba" else "arcade"] = t
        if sport == "foot":
            B = api("query($s:String!){user(slug:$s){boards(sport:FOOTBALL,mode:CAREER,rarities:[limited]){... on CareerBoard{so5Competition{slug} steps{level target}}}}}", s=PROFIL)["user"]["boards"]
            r["pro"] = {**vieux.get("pro", {}), **{PRO[c]: _pas(b) for b in B for c in [(b.get("so5Competition") or {}).get("slug")] if c in PRO and _pas(b)}}
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt): raise
        print("  paliers : lecture impossible, on garde les derniers :", str(e)[:200])
    r = {**vieux, **r}; os.makedirs("cache", exist_ok=True); json.dump(r, open(f, "w")); print("  paliers :", r); return r
