"""Troisième modèle de score, joueurs de champ : toutes les statistiques détaillées du joueur, apprises sur une cible sans la chance.

La cible remplace les buts et passes réels par ce que valaient les occasions (xG + xA). Trois familles sont moyennées : arbres, linéaire, forêt.
Il corrige la prévision des deux autres modèles, dans une limite de 3 points, et seulement pour les joueurs dont on connaît assez de matchs et projetés à plus de 41 points (en dessous, il n'apporte rien).
Mesuré à l'aveugle sur 20 000 titularisations de 2026 : mieux à tous les postes et dans les quatre championnats.
"""
import numpy as np, pandas as pd
from scipy.stats import poisson
from .score import PO, GRANDS, EUROPE, ridge
from .bzzoiro import CHAMPS, PLUS
NUM = [c for c in PLUS if c not in ("rating", "market_value_eur")] + ["key_pass", "total_shots", "expected_goals", "expected_assists"]
LV, PART, PLAFOND, ETIRE = np.array([35, 60, 70, 80, 90, 100.]), .6, 3., .25
FX = ["f_mv", "f_part", "f_part3", "f_env", "f_opp", "f_min_s", "f_n", "f_ici", "f_repos", "f_l5", "f_l15", "lf", "la", "dom"]
COL = ["q%d_%s" % (h, c) for h in (8, 25) for c in NUM + ["m"]] + ["b6", "b20", "b45", "txg", "txa", "tpen", "tsot", "tshot", "note"] + FX


def joueurs(C, futur=None):
    """Sommes glissantes de chaque statistique avant chaque match ; futur : date du prochain, ajouté pour tout le monde."""
    B = pd.DataFrame([[k] + p for k, w in C.items() for p in w["s"]], columns=["ev"] + list(CHAMPS + PLUS)); B[NUM] = B[NUM].astype(float).fillna(0); B["rating"] = B.rating.astype(float)
    B["date"] = pd.to_datetime(B.ev.map({k: pd.Timestamp(v["d"]) for k, v in C.items()}), utc=True); B = B[B.player_id.notna()].sort_values("date", kind="stable").drop_duplicates(["ev", "player_id"]); B["m90"] = B.minutes_played.astype(float) / 90
    B = B[["ev", "player_id", "date", "m90", "rating"] + NUM]
    if futur is not None:
        F = B[["player_id"]].drop_duplicates().assign(ev="futur", date=futur, m90=0., rating=np.nan); F[NUM] = 0.; B = pd.concat([B[B.date < futur], F], ignore_index=True)
    g = B.groupby("player_id"); O = {}
    for h in (8, 25):
        for c in NUM + ["m90"]: O["q%d_%s" % (h, "m" if c == "m90" else c)] = g[c].transform(lambda t: t.shift().ewm(halflife=h).sum())
    O["note"] = g.rating.transform(lambda t: t.shift().ewm(halflife=12, ignore_na=True).mean()); O = pd.DataFrame(O); O.index = pd.MultiIndex.from_arrays([B.ev, B.player_id.astype(float)]); return O


def brut(X, S):
    """X : lignes du deuxième modèle ; S : sortie de joueurs()."""
    j = pd.MultiIndex.from_arrays([X.ev, X.bp.astype(float)]); X = X.copy(); Z = S.reindex(j); Z.index = X.index
    for c in S: X[c] = Z[c] if c == "note" else Z[c].fillna(0)
    return X


class Troisieme:
    def __init__(s, T, reglage=None):
        """T : titularisations passées (sortie de brut)."""
        q = T.groupby("pos"); s.m0 = {h: {c: (q["q%d_%s" % (h, c)].sum() / q["q%d_m" % h].sum()).to_dict() for c in NUM} for h in (8, 25)}; s.a0 = q.aaj.mean().to_dict()
        s.t0 = {c: (q["f_" + c].sum() / q["f_%s_e" % c].sum()).to_dict() for c in ("xg", "xa")}; s.v0 = {c: (q["f_" + c].sum() / q.f_vol_e.sum()).to_dict() for c in ("pen", "sot", "shot")}
        T = T[T.pos != "Goalkeeper"]; X = s.x(T); xm = (T.xg.where(T.xg.notna(), T.xgs).fillna(0) + T.xa.where(T.xa.notna(), T.xas).fillna(0)).clip(0, 4).values.astype(float)
        y = T.score - T.dec + sum(poisson.pmf(k, xm) * LV[k] for k in range(5)) + poisson.sf(4, xm) * 100; y = (y + (T.score - y).groupby(T.pos).transform("mean")).values.astype(float); s.n = len(T)
        import lightgbm as lgb
        from sklearn.ensemble import ExtraTreesRegressor
        A = s.f(X, T); s.md = np.nanmedian(A, 0)
        s.g = [lgb.train(dict(objective="l2", learning_rate=.03, num_leaves=15, min_child_samples=200, feature_fraction=.3, bagging_fraction=.7, bagging_freq=1, lambda_l2=50, verbose=-1, num_threads=4, seed=i), lgb.Dataset(A, y), 250) for i in range(3)]
        s.e = ExtraTreesRegressor(300, min_samples_leaf=25, max_features=.3, n_jobs=4, random_state=0).fit(s.plein(A), y); s.l = {}
        for p in PO[1:]:
            u = (T.pos == p).values; m, e = X[u].mean(), X[u].std() + 1e-9; s.l[p] = (m, e, ridge(((X[u] - m) / e).fillna(0).clip(-4, 4).values, pd.Series(y[u]), None, 1500))
    def plein(s, A): return np.where(np.isnan(A), s.md, A)
    def f(s, X, T): return np.column_stack([X.values.astype(float), T.pos.map({p: i for i, p in enumerate(PO)}).astype(float), T.comp.map({c: i for i, c in enumerate(GRANDS)}).fillna(9).astype(float)])
    def x(s, T):
        p = T.pos; O = {}
        for h in (8, 25):
            n = T["q%d_m" % h].astype(float); O["q%d_m" % h] = n
            for c in NUM: O["q%d_%s" % (h, c)] = (T["q%d_%s" % (h, c)] + 4 * p.map(s.m0[h][c])) / (n + 4)
        for h in (6, 20, 45): O["b%d" % h] = (T["f_aa%d" % h] + 4 * p.map(s.a0)) / (T["f_aa%d_e" % h] + 4)
        for c in ("xg", "xa"): O["t" + c] = (T["f_" + c] + 6 * p.map(s.t0[c])) / (T["f_%s_e" % c] + 6)
        for c in ("pen", "sot", "shot"): O["t" + c] = (T["f_" + c] + 8 * p.map(s.v0[c])) / (T.f_vol_e + 8)
        for c in ["note"] + FX: O[c] = T[c].astype(float)
        return pd.DataFrame(O, index=T.index)[COL]
    def __call__(s, T):
        o = pd.Series(np.nan, T.index); u = T.pos.isin(PO[1:]); T = T[u]
        if not len(T): return o
        X = s.x(T); A = s.f(X, T); l = pd.Series(0., T.index)
        for p, (m, e, r) in s.l.items():
            v = (T.pos == p).values
            if v.any(): l[v] = r(((X[v] - m) / e).fillna(0).clip(-4, 4).values)
        o[u] = (np.mean([g.predict(A) for g in s.g], 0) + l.values + s.e.predict(s.plein(A))) / 3; return o


def final(p, k=None, n=None):
    """p : mélange des deux premiers modèles ; k : troisième ; n : matchs connus du joueur. Sans k, l'ancienne règle s'applique telle quelle."""
    p = np.asarray(p, float); vieux = p + .15 * np.clip(p - 52, 0, None)   # les tout meilleurs dépassent leur projection
    if k is None: return vieux
    n = np.nan_to_num(np.asarray(n, float)); d = PART * (np.asarray(k, float) - vieux) * n / (n + 3) * np.clip((vieux - 41) / 4, 0, 1); x = p + PLAFOND * np.tanh(d / PLAFOND); return np.where(np.isfinite(d) & (n > 0), x + ETIRE * np.clip(x - 52, 0, None), vieux)


def table(W): return W[(W.gid != "futur") & W.prim & (W.comp.isin(GRANDS) | W.comp.isin(EUROPE)) & (W.gameStarted == 1) & (W.date > "2025-08-01") & W.lf.notna()].drop_duplicates(["slug", "gid"])


def aveugle(T, blocs=5):
    """Prévision de chaque titularisation passée par un modèle qui ne l'a pas vue : sert à apprendre la dispersion."""
    b = np.searchsorted(T.date.quantile(np.linspace(0, 1, blocs + 1)[1:-1]).values, T.date.values); o = pd.concat([Troisieme(T[b != k])(T[b == k]) for k in range(blocs)])
    return pd.DataFrame({"k": o, "n": T.q25_m.reindex(o.index)}).set_axis(pd.MultiIndex.from_frame(T.loc[o.index, ["slug", "gid"]]))
