"""Annoncé contre réel. Garde la dernière prévision faite avant chaque match, la compare ensuite au vrai score,
et suit les équipes réellement engagées sur les paliers par chaque compte relié (lecture publique, résultat visible par lui seul).

    python suivi.py foot site/sorare-data.json      python suivi.py nba sortie/nba.json
"""
import json, os, pickle, sys, time
from datetime import datetime, timezone
import numpy as np
Q = (.05, .1, .2, .35, .5, .65, .8, .9, .95); PO = ("Goalkeeper", "Defender", "Midfielder", "Forward"); JOUR = 86400
MEME = ((0, .31, .11, 0), (.31, .22, .1, 0), (.11, .1, .07, .05), (0, 0, .05, .07))            # coéquipiers, par postes G D M F
FACE = ((0, -.03, -.1, -.25), (-.03, -.05, -.12, -.17), (-.1, -.12, -.09, -.1), (-.25, -.17, -.1, -.02))  # adversaires du même match
ts = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()
jour = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")


def chance(E, cible, hi=100):
    "même calcul que la page. E : liste de (moyenne, 9 quantiles, facteur, poste, club, adversaire, heure du match)"
    z = np.ones(1); L = []
    for e, q, f, *_ in E:
        X = np.array([max(0, q[0] - .9 * (q[2] - q[0])), *q, min(hi, q[8] + .9 * (q[8] - q[6]))]) * f
        for i in range(1, 11): X[i] = max(X[i], X[i - 1] + 1e-6)
        n = int(np.ceil(X[10])) + 2; z = np.convolve(z, np.diff(np.interp(np.arange(n + 1) - .5, X, (0, *Q, 1), left=0, right=1))); L.append((e * f, max(1, (q[6] - q[2]) / 1.683) * f))
    x = np.arange(len(z)); m = (z * x).sum(); v = (z * (x - m) ** 2).sum(); M = sum(a for a, _ in L); c = 0
    for i in range(len(E)):
        for j in range(i):
            a, b = E[i], E[j]
            if a[3] is None or a[6] != b[6]: continue
            r = MEME if a[4] == b[4] else FACE if a[5] == b[4] else None
            if r: c += 2 * r[a[3]][b[3]] * L[i][1] * L[j][1]
    y = m + (cible - .5 - M) / max(.5, 1 + c / max(1, v)) ** .5; A = np.cumsum(z); i = int(np.floor(y))
    return 1. if y < 0 else 0. if i + 1 >= len(A) else float(np.clip(1 - A[i] - (A[i + 1] - A[i]) * (y - i), 0, 1))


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


LIRE = """query($s:String!){user(slug:$s){boardsLineups(sport:%s,mode:CAREER,rarity:%s,first:50){nodes{... on TaskLineup{id aasmState score board{title} step{level target}
 taskAppearances{captain position brut:score(withBonus:false) player{slug} card{power} game{date}}}}}}}"""


def equipes(api, slug, nba, V, P, t):
    "V : équipes déjà vues de ce compte, mises à jour"
    for r in ("common", "limited", "rare"):
        try: N = api(LIRE % ("NBA" if nba else "FOOTBALL", r), s=slug)["user"]["boardsLineups"]["nodes"]
        except (Exception, SystemExit) as e: print("  équipes illisibles :", str(e)[:160]); continue
        for x in N:
            A = [a for a in (x or {}).get("taskAppearances") or [] if a.get("player") and a.get("game") and a.get("card")]
            if len(A) != 5 or not (x.get("step") or {}).get("target"): continue
            H = [ts(a["game"]["date"]) for a in A]; T = x["step"]["target"]; v = V.setdefault(x["id"], {}); E = []
            for a, h in zip(A, H):
                pos = (a.get("position") or "").lower(); k = 0 if nba else next((i for i, z in enumerate(PO) if z.lower() in pos), None); L = [""] if nba else [PO[k]] if k is not None else PO
                q = next((P[c] for z in L for c in ["%s|%s|%s" % (a["player"]["slug"], z, jour(h))] if c in P), None)
                if q: E.append((q[0], q[1], float(a["card"]["power"] or 1) + (.5 if a.get("captain") and not nba else 0), None if nba else k, q[2], q[3], q[4]))
            v.update(d=min(H), f=max(H), b=(x.get("board") or {}).get("title") or "", r=r, n=x["step"]["level"], T=T, s=round(x.get("score") or 0, 1), e=x.get("aasmState"))
            if len(E) == 5: v["c"] = round(chance(E, T, 110 if nba else 100), 4); v["m"] = round(sum(e[0] * e[2] for e in E), 1)
            fini = t > max(H) + 4 * 3600 and (x.get("aasmState") != "READY" or t > max(H) + 2 * JOUR)
            if fini or v["s"] >= T: v["ok"] = int(v["s"] >= T); v["a"] = sum(not (a.get("brut") or 0) > 0 for a in A) if fini else 0
    for k in [k for k, v in V.items() if v["d"] < t - 400 * JOUR]: del V[k]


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
    nba = sport == "nba"; t = time.time(); f = "cache/suivi2_%s.json" % sport; S = json.load(open(f)) if os.path.exists(f) else {"P": {}, "R": [], "L": {}}; d = json.load(open(chemin)); n = note(S["P"], d, nba, t)
    import sorare_collecte, supa
    try: U = [u["sorare_slug"] for u in supa.gens()]
    except Exception as e: U = []; print("  comptes illisibles :", str(e)[:120])
    api = sorare_collecte.Api(os.environ["SORARE_API_KEY"].strip())
    for u in U: equipes(api, u, nba, S["L"].setdefault(u, {}), S["P"], t)
    reels(S["P"], S["R"], nba, t); S["R"] = S["R"][-60000:]; os.makedirs("cache", exist_ok=True); json.dump(S, open(f, "w"), separators=(",", ":"))
    d["mes"] = {u: sorted(([round(v["d"]), v["b"], v["r"], v["n"], v["T"], v["s"], v.get("c"), v.get("ok"), v.get("a", 0)] for v in L.values()), reverse=True)[:150] for u, L in S["L"].items()}
    json.dump(d, open(chemin, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    A = [v for L in S["L"].values() for v in L.values()]; F = [v for v in A if v.get("ok") is not None and v.get("c") is not None and not v.get("a")]
    print("  suivi %s : %d prévisions photographiées, %d matchs vérifiés | équipes engagées %d, avec chance connue %d, jugées %d : annoncé %.1f, réel %d" % (sport, n, len(S["R"]), len(A), sum("c" in v for v in A), len(F), sum(v["c"] for v in F), sum(v["ok"] for v in F)))
    R = np.array([x[1:] for x in S["R"]], float)
    if len(R) > 50:
        h = R[:, 0] >= (52 if not nba else 35); g = lambda c, w=slice(None): 100 * np.mean(R[w, 4] >= R[w, c]); print("  fiabilité : écart moyen %+.2f | meilleurs %+.2f (%d) | seuil à 80 %% dépassé %.0f %%, à 20 %% %.0f %%, à 5 %% %.1f %% | meilleurs, à 20 %% : %.0f %%" % ((R[:, 4] - R[:, 0]).mean(), (R[h, 4] - R[h, 0]).mean() if h.any() else 0, h.sum(), g(1), g(2), g(3), g(2, h) if h.any() else 0))


if __name__ == "__main__": main(*sys.argv[1:3])
