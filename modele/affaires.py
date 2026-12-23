"""Bonnes affaires : prix d'une carte face au prix attendu pour ce joueur, d'après toutes les autres cartes en vente."""
import json, numpy as np, pandas as pd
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

def calcule(site):
    T = table(site); n = 0
    for p in site["players"]: p.pop("aff", None)
    if len(T) < 300 or T.prix.notna().sum() < 300: return
    m = attendu(T); v, qui = voisins(T); v = v.fillna(m).astype(float); T["est"] = np.sqrt(m * v); prudent = np.minimum(m, v); by = {p["s"]: p for p in site["players"]}; T["ecart"] = np.log(T.prix.astype(float) / T.est); err = T.groupby(["r", "k"]).ecart.transform(lambda s: s.abs().median()); rang = T.groupby(["r", "k", "pos"]).e.rank(pct=True)
    # nettement sous le prix attendu (au-delà de l'erreur habituelle), dans la meilleure moitié de son poste, titulaire probable, et un vrai écart en euros
    deux = np.log(T.prix.astype(float) / prudent)   # les deux méthodes doivent être d'accord
    T["top"] = (deux < np.minimum(-.29, -1.1 * err)) & (rang >= .55) & (T.start >= 60) & ~T["abs"] & (prudent - T.prix >= .5); T["est"] = np.where(T.top, prudent, T.est)
    for i, x in T[T.prix.notna()].iterrows():
        by[x.s].setdefault("aff", {}).setdefault(x.r, {})[x.k] = [round(float(x.est), 2), int(x.top), qui.get(i, [])[:3]]; n += int(x.top)
    print("  bonnes affaires : %d sur %d prix (%s) | erreur habituelle %s" % (n, int(T.prix.notna().sum()), T[T.top].groupby(["r", "k"]).size().to_dict(), {"%s %s" % k: "%.0f %%" % (100 * (np.exp(v) - 1)) for k, v in T.groupby(["r", "k"]).ecart.apply(lambda s: s.abs().median()).items()}))
