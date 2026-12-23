"""Bonnes affaires : prix d'une carte face au prix attendu pour ce joueur, d'après toutes les autres cartes en vente."""
import json, sys, time, numpy as np, pandas as pd
GRANDS = ("premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr")
K, POIDS = 14, dict(e=1.6, l15=.8, dec=.5, start=.7, mv=1.2)

def table(site):
    """Une ligne par joueur et par sorte de carte : ce qu'on attend de lui, et son prix."""
    try: mv = json.load(open("cache/mv.json"))
    except (OSError, ValueError): mv = {}
    L = []
    for p in site["players"]:
        if p["lg"] not in GRANDS: continue
        for k in ("in", "cl"):
            po = p["pos"] if k == "in" else p["posc"]; G = [g for g in p["games"] if g.get("cp") == p["lg"] and (g.get("m") or {}).get(po)][:3]; f = (p.get("pf") or {}).get(po) or {}
            if not G or f.get("l15") is None: continue
            st = [g["start"] for g in G if g.get("start") is not None]
            for r in p["price"]:
                L.append(dict(s=p["s"], n=p["n"], lg=p["lg"], pos=po, r=r, k=k, e=np.mean([g["m"][po]["e"] for g in G]), dec=np.mean([g["m"][po]["d"] for g in G]), l15=f["l15"], start=np.mean(st) if st else np.nan, mv=np.log(mv.get(p["s"], np.nan)), prix=p["price"][r].get(k), abs=bool(p.get("abs"))))
    return pd.DataFrame(L)

def voisins(T, k=K, poids=POIDS, ligue=.35):
    """Prix attendu : médiane pondérée des cartes de joueurs les plus ressemblants, sans compter la carte elle-même."""
    est, qui = pd.Series(np.nan, T.index), {}
    for _, t in T.groupby(["r", "k", "pos"]):
        Z = np.column_stack([poids[c] * ((t[c] - t[c].mean()) / (t[c].std() + 1e-9)).fillna(-.3) for c in poids]); lg = t.lg.values; lp = np.log(t.prix.astype(float).values); ok = np.isfinite(lp)
        if ok.sum() < 25: continue
        for i, x in enumerate(t.index):
            q = np.sqrt(((Z - Z[i]) ** 2).sum(1)) + ligue * (lg != lg[i]); q[~ok] = 1e9; q[i] = 1e9; v = np.argsort(q)[:k]; w = 1 / (.25 + q[v]); o = np.argsort(lp[v]); c = np.cumsum(w[o]); est[x] = np.exp(np.interp(.5 * c[-1], c - w[o] / 2, lp[v][o])); qui[x] = [t.s.values[a] for a in v[:4]]
    return est, qui

def attendu(T):
    """Prix attendu de chaque carte, appris sur les autres joueurs, plus le prix du même joueur dans ses autres cartes."""
    from sklearn.ensemble import HistGradientBoostingRegressor as H
    y = np.log(T.prix.astype(float)); ok = y.notna(); g = T.r + "|" + T.k; X = pd.concat([T[["e", "dec", "l15", "start", "mv"]], pd.get_dummies(T[["pos", "lg", "r", "k"]]).astype(float)], axis=1)
    P = T.assign(g=g, y=y).pivot_table(index="s", columns="g", values="y")
    for c in P.columns: X["p_" + c] = np.where(g == c, np.nan, T.s.map(P[c]))
    X = X[[c for c in X if X[c].nunique() > 1]]; p = pd.Series(0., T.index); pli = pd.Series(np.random.default_rng(0).integers(0, 8, len(T)), T.index)
    for q in range(8):
        a, b = (pli != q) & ok, pli == q
        for r in range(3): p[b] += H(loss="absolute_error", max_iter=250, learning_rate=.05, max_leaf_nodes=16, min_samples_leaf=20, l2_regularization=5, random_state=r, max_features=.6).fit(X[a], y[a]).predict(X[b]) / 3
    return np.exp(p)

def lire(f):
    try: return json.load(open(f))
    except (OSError, ValueError): return {}

def historique(site, t):
    """Prix le plus bas de chaque carte, noté à chaque changement et gardé 120 jours."""
    H = lire("cache/prix.json")
    for p in site["players"]:
        if p["lg"] not in GRANDS: continue
        for r, v in p["price"].items():
            for k in ("in", "cl"):
                h = H.setdefault("%s|%s|%s" % (p["s"], r, k), []); x = v.get(k)
                if (h or x is not None) and (not h or h[-1][1] != x): h.append([int(t), x])
    for c, h in list(H.items()):
        while len(h) > 1 and h[1][0] < t - 120 * 86400: h.pop(0)
        if not h: del H[c]
    json.dump(H, open("cache/prix.json", "w")); return H

def avant(h, q):
    """Prix affiché à l'instant q, ou rien si on ne le suivait pas encore."""
    v = [x for a, x in h if a <= q]; return v[-1] if v else None

def suivi(T, H, t):
    """Que deviennent les bonnes affaires signalées ? Prix 7 jours après, comparé aux cartes non signalées."""
    S = lire("cache/suivi.json")
    for x in T[T.top == 1].itertuples():
        c = "%s|%s|%s" % (x.s, x.r, x.k)
        if c not in S or t - S[c]["t"] > 45 * 86400: S[c] = {"t": int(t), "p": float(x.prix), "e": float(x.est)}
    for c, v in S.items():
        if "p7" not in v and t - v["t"] > 7 * 86400 and avant(H.get(c, []), v["t"] + 7 * 86400): v["p7"] = avant(H[c], v["t"] + 7 * 86400)
    json.dump(S, open("cache/suivi.json", "w")); m = [np.log(v["p7"] / v["p"]) for v in S.values() if v.get("p7")]
    tous = [np.log(b / a) for a, b in ((avant(h, t - 7 * 86400), h[-1][1]) for h in H.values()) if a and b]
    return {"n": len(m), "hausse": round(100 * (float(np.exp(np.median(m))) - 1)), "marche": round(100 * (float(np.exp(np.median(tous))) - 1)) if tous else 0} if len(m) >= 15 else None

def calcule(site):
    T = table(site); t = time.time(); tp = site.get("maj", {}).get("prix", t); H = historique(site, tp)
    for p in site["players"]: p.pop("aff", None)
    if len(T) < 300 or T.prix.notna().sum() < 300: return
    m = attendu(T); v, qui = voisins(T); v = v.fillna(m).astype(float); T["est"] = np.sqrt(m * v); bas, haut = np.minimum(m, v), np.maximum(m, v); by = {p["s"]: p for p in site["players"]}; P = T.prix.astype(float); T["ecart"] = np.log(P / T.est); err = T.groupby(["r", "k"]).ecart.transform(lambda s: s.abs().median()); rang = T.groupby(["r", "k", "pos"]).e.rank(pct=True)
    # ventes réelles des 45 derniers jours : prix du milieu et nombre
    V = lire("cache/ventes2.json"); R = [[e for q, e, _ in V.get(x.s, {}).get("%s|%s" % (x.r, x.k), []) if t - q < 45 * 86400] for x in T.itertuples()]; T["nv"] = [len(z) for z in R]; T["vente"] = [float(np.median(z)) if z else np.nan for z in R]; vu = T.nv >= 3
    # à acheter : les deux méthodes, et les vraies ventes quand on en a, valent nettement plus que l'annonce ; bon joueur, titulaire probable
    bas = np.where(T.nv >= 2, np.minimum(bas, T.vente), bas)
    achat = (np.log(P / bas) < -np.maximum(.29, 1.1 * err)) & (rang >= .55) & (T.start >= 60) & ~T["abs"] & (bas - P >= .5)
    # à vendre : les deux méthodes le trouvent trop cher, et les vraies ventes confirment qu'on trouve preneur à ce niveau
    net = np.where(vu, np.minimum(P, T.vente), P); vente = (np.log(net / haut) > np.maximum(.22, .8 * err)) & (net - haut >= .3)
    T["top"] = np.where(achat, 1, np.where(vente, -1, 0)); T["est"] = np.where(achat, bas, np.where(vente, haut, T.est))
    for i, x in T[T.est.notna()].iterrows():
        h = H.get("%s|%s|%s" % (x.s, x.r, x.k), []); sem = avant(h, tp - 7 * 86400)
        by[x.s].setdefault("aff", {}).setdefault(x.r, {})[x.k] = [round(float(x.est), 2), int(x.top) if pd.notna(x.prix) else 0, qui.get(i, [])[:3], [int(x.nv), round(float(x.vente), 2)] if x.nv else 0, sem or 0]
    site["suivi"] = suivi(T, H, t); q = T[T.nv >= 3]; e = np.log(q.prix.astype(float) / q.vente)
    print("  affaires : %d à acheter, %d à vendre sur %d prix %s | erreur habituelle %s" % (achat.sum(), vente.sum(), P.notna().sum(), T[T.top != 0].groupby(["r", "k", "top"]).size().to_dict(), {"%s %s" % k: "%.0f %%" % (100 * (np.exp(v) - 1)) for k, v in T.groupby(["r", "k"]).ecart.apply(lambda s: s.abs().median()).items()}))
    print("  ventes réelles : %d cartes avec au moins 3 ventes | annonce / vente habituelle %.2f | écart estimation / vente %.0f %% | prix suivis %d | suivi %s" % (len(q), np.exp(e.median()), 100 * (np.exp(np.log(q.est / q.vente).abs().median()) - 1), len(H), site["suivi"])); return T

if __name__ == "__main__":
    site = json.load(open(sys.argv[1])); calcule(site); json.dump(site, open(sys.argv[1], "w", encoding="utf8"), ensure_ascii=False)
