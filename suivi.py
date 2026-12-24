"""Annoncé contre réel. Garde la dernière prévision faite avant chaque match et la compare ensuite au vrai score.

    python suivi.py foot site/sorare-data.json      python suivi.py nba sortie/nba.json
"""
import json, os, pickle, sys, time
from datetime import datetime, timezone
import numpy as np
JOUR = 86400
ts = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()
jour = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")


def note(P, d, nba, t):
    "photographie des prévisions des matchs à venir ; elle se fige au coup d'envoi"
    n = 0
    for p in d["players"]:
        for g in p["games"][:4]:
            h = ts(g["date"])
            if not t < h < t + 6 * JOUR: continue
            for po, m in ([("", g)] if nba else (g.get("m") or {}).items()):
                if m.get("q"): P["%s|%s|%s" % (p["s"], po, jour(h))] = [m["e"], m["q"], p["club"], g["opp"], h, 1 if g.get("out") or g.get("inc") else None if nba else g.get("start")]; n += 1
    return n


def reels(P, R, nba, t):
    "vrais scores des matchs passés, joueurs entrés dès le début seulement (foot) ou ayant joué (NBA)"
    X = {}
    if nba:
        if os.path.exists("cache/nba.json"):
            B = json.load(open("cache/nba.json"))
            for g, L in B.get("feuilles", {}).items():
                if g in B["liste"]:
                    for x in L:
                        if x[6]: X["%s||%s" % (x[0], B["liste"][g][0][:10])] = float(x[3])
    elif os.path.exists("cache/etat.pkl"):
        d = pickle.load(open("cache/etat.pkl", "rb"))[0]; d = d[(d.gameStarted == 1) & (d.date > d.date.max() - np.timedelta64(20, "D"))]
        X = {"%s|%s|%s" % (s, p, a.strftime("%Y-%m-%d")): float(y) for s, p, a, y in zip(d.slug, d.pos, d.date, d.score)}
    for k in [k for k, v in P.items() if v[4] < t - 6 * 3600]:
        if k in X: v = P.pop(k); R.append([jour(v[4]), v[0], v[1][2], v[1][6], v[1][8], round(X[k], 1)])
        elif P[k][4] < t - 12 * JOUR: del P[k]


def main(sport, chemin):
    nba = sport == "nba"; t = time.time(); f = "cache/suivi2_%s.json" % sport; S = json.load(open(f)) if os.path.exists(f) else {"P": {}, "R": []}; d = json.load(open(chemin)); n = note(S["P"], d, nba, t)
    S.pop("L", None)
    reels(S["P"], S["R"], nba, t); S["R"] = S["R"][-60000:]; os.makedirs("cache", exist_ok=True); json.dump(S, open(f, "w"), separators=(",", ":"))
    print("  suivi %s : %d prévisions photographiées, %d matchs vérifiés" % (sport, n, len(S["R"])))
    R = np.array([x[1:] for x in S["R"]], float)
    if len(R) > 50:
        h = R[:, 0] >= (52 if not nba else 35); g = lambda c, w=slice(None): 100 * np.mean(R[w, 4] >= R[w, c]); print("  fiabilité : écart moyen %+.2f | meilleurs %+.2f (%d) | seuil à 80 %% dépassé %.0f %%, à 20 %% %.0f %%, à 5 %% %.1f %% | meilleurs, à 20 %% : %.0f %%" % ((R[:, 4] - R[:, 0]).mean(), (R[h, 4] - R[h, 0]).mean() if h.any() else 0, h.sum(), g(1), g(2), g(3), g(2, h) if h.any() else 0))


if __name__ == "__main__": main(*sys.argv[1:3])
