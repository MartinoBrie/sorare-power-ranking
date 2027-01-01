"""Dispersion des scores : pour chaque joueur et chaque match, le score dépassé dans 95 % ... 5 % des cas.

La projection dit la moyenne ; ici on apprend la forme autour d'elle (résidus standardisés, forêts de quantiles), sur des prévisions hors échantillon.
L'irrégularité passée d'un joueur est surtout du hasard : elle n'entre que rapprochée de la normale (panachage).
"""
import numpy as np, pandas as pd
Q = (.05, .1, .2, .35, .5, .65, .8, .9, .95)
GB = dict(objective="quantile", learning_rate=.03, feature_fraction=.5, bagging_fraction=.8, bagging_freq=1, lambda_l2=20, verbose=-1, num_threads=4)
def volatilite(j, z, h=30., k=40.):
    "carrés des écarts passés du joueur (lignes déjà dans l'ordre du temps), tirés vers 1 ; renvoie avant chaque match"
    z2 = np.clip(np.asarray(z, float), -3.5, 3.5) ** 2; f = .5 ** (1 / h); S = {}; o = np.empty(len(z2))
    for i, (a, b) in enumerate(zip(j, z2)):
        s, n = S.get(a, (0., 0.)); o[i] = (s + k * .5) / (n + k * .5)
        if b == b: S[a] = (s * f + b, n * f + 1)
    return o, {a: (s + k * .5) / (n + k * .5) for a, (s, n) in S.items()}
class Risque:
    def __init__(s, X, p, y, lo, hi, arbres=250, feuilles=8, mini=400):
        import lightgbm as lgb
        p = np.asarray(p, float); y = np.asarray(y, float); s.lo, s.hi = lo, hi; s.c = list(X.columns); s.b = np.percentile(p, (1, 99)); s.pol = np.polyfit(p, (y - p) ** 2, 2); z = (y - p) / s.sd(p)
        s.m = [lgb.train({**GB, "alpha": q, "num_leaves": feuilles, "min_child_samples": mini}, lgb.Dataset(X.astype(float), z), arbres) for q in Q]
    def sd(s, p): return np.sqrt(np.clip(np.polyval(s.pol, np.clip(p, *s.b)), 9, None))
    def quantiles(s, X, p):
        p = np.asarray(p, float); sd = s.sd(p); return np.clip(np.sort(np.column_stack([p + m.predict(X[s.c].astype(float)) * sd for m in s.m]), axis=1), s.lo, s.hi)
def pmf(q, mul=1., n=160, hi=100.):
    "distribution au point près d'un score multiplié par mul, à partir de ses quantiles ; même calcul que la page (loi())"
    q = np.asarray(q, float); a, b = max(0., q[0] - .9 * (q[2] - q[0])), min(hi, q[-1] + .9 * (q[-1] - q[-3])); x = np.concatenate([[a], q, [b]]) * mul; c = np.concatenate([[0], Q, [1]]); x = np.maximum.accumulate(x + np.arange(11) * 1e-6)
    return np.diff(np.interp(np.arange(n + 1) - .5, x, c, left=0, right=1))
def tasse(q):
    "forme publiée : entiers, sauf les scores à 80 % et à 20 % au dixième"
    return [round(float(x), 1) if i in (2, 6) else int(round(float(x))) for i, x in enumerate(q)]
# ---- foot : appris sur les titularisations des grands championnats, chaque bloc de dates prévu par les autres
PO = ("Goalkeeper", "Defender", "Midfielder", "Forward")
def _foot(p, pdec, vol, pos): return pd.DataFrame(dict(p=np.asarray(p, float), pdec=np.asarray(pdec, float), vol=np.asarray(vol, float), **{"p" + q[:1]: (np.asarray(pos) == q) * 1. for q in PO}))
def foot(A, AW, mecanique, predit, melange, blocs=5, final=None):
    "A, AW : lignes d'apprentissage des deux modèles ; renvoie une fonction (pred, pdec, slug, poste) -> quantiles"
    ix = lambda T: T.sort_values("date").set_index(["slug", "gid"], drop=False).rename_axis(["s_", "g_"]).pipe(lambda t: t[~t.index.duplicated()])
    A, AW = ix(A), ix(AW); c = A.date.quantile(np.linspace(0, 1, blocs + 1)[1:-1]).values; b, w = np.searchsorted(c, A.date.values), np.searchsorted(c, AW.date.values)
    F = pd.concat([melange(mecanique(A[b != k], A[b == k]), predit(AW[w != k], AW[w == k])) for k in range(blocs)]); F = F[F.pred.notna()]
    if final is not None: F = F.assign(pred=final(F))   # même correction que la projection publiée
    F = F.sort_values("date", kind="stable"); r = F.score - F.pred
    z = r / np.sqrt(np.clip(np.polyval(np.polyfit(F.pred, r ** 2, 2), F.pred.clip(35, 75)), 30, None)); vol, fin = volatilite(F.slug.values, z.values)
    m = Risque(_foot(F.pred, F.pdec, vol, F.pos.values), F.pred.values, F.score.values, 0, 100, 150, 6, 250); m.n = len(F)
    f = lambda p, pdec, slug, pos: m.quantiles(_foot(p, pdec, [fin.get(s, 1.) for s in slug], pos), p); f.n = len(F); return f
