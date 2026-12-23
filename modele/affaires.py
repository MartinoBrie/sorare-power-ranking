"""Bonnes affaires : le prix d'une carte face à celui des cartes de joueurs comparables (même poste, même rareté, même saison)."""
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
    est, qui, dis = pd.Series(np.nan, T.index), {}, pd.Series(np.nan, T.index)
    for _, t in T.groupby(["r", "k", "pos"]):
        Z = np.column_stack([poids[c] * ((t[c] - t[c].mean()) / (t[c].std() + 1e-9)).fillna(-.3) for c in poids]); lg = t.lg.values; lp = np.log(t.prix.astype(float).values); ok = np.isfinite(lp)
        if ok.sum() < 25: continue
        for i, x in enumerate(t.index):
            q = np.sqrt(((Z - Z[i]) ** 2).sum(1)) + ligue * (lg != lg[i]); q[~ok] = 1e9; q[i] = 1e9; v = np.argsort(q)[:k]; w = 1 / (.25 + q[v]); o = np.argsort(lp[v]); c = np.cumsum(w[o]); est[x] = np.exp(np.interp(.5 * c[-1], c - w[o] / 2, lp[v][o])); dis[x] = np.exp(lp[v]).std(); qui[x] = [t.s.values[a] for a in v[:4]]
    return est, qui

def calcule(site):
    T = table(site); n = 0
    for p in site["players"]: p.pop("aff", None)
    if len(T) < 300: return
    est, qui = voisins(T); by = {p["s"]: p for p in site["players"]}; T["est"] = est; T["ecart"] = np.log(T.prix.astype(float) / T.est); err = T.groupby(["r", "k"]).ecart.transform(lambda s: s.abs().median()); med = T.groupby(["r", "k", "pos"]).e.transform("median")
    T["top"] = (T.ecart < np.minimum(-.29, -1.15 * err)) & (T.e >= med) & (T.start >= 60) & ~T["abs"] & (T.prix >= .3)
    for i, x in T[T.est.notna()].iterrows():
        a = by[x.s].setdefault("aff", {}).setdefault(x.r, {}); a[x.k] = [round(float(x.est), 2), int(x.top), qui[i][:3]]; n += int(x.top)
    print("  bonnes affaires : %d sur %d prix | écart habituel au prix attendu %s" % (n, int(T.prix.notna().sum()), {"%s %s" % k: "%.0f %%" % (100 * (np.exp(v) - 1)) for k, v in T.groupby(["r", "k"]).ecart.apply(lambda s: s.abs().median()).items()}))
