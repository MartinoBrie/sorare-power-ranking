import sys; sys.path.insert(0, "recherche")
from base import *
from scipy.stats import spearmanr, poisson
from scipy.optimize import brentq, minimize
pd.set_option("display.width", 200, "display.max_columns", 40, "display.max_rows", 200)
d = sorare(); p, m = fpl(); r = relier(d, p)
pl = d[(d.comp == "premier-league-gb-eng")].copy()
print("lien", len(r), "sur", pl[pl.minsPlayed > 0].j.nunique(), "accord minutes", (r["sum"].sum() / r["size"].sum()).round(3))
print("non reliés avec >300 min", pl[~pl.j.isin(r.j) & (pl.date > "2025-08-01")].groupby("nom").minsPlayed.sum().loc[lambda x: x > 300].to_dict())
# 1. projectedScore : connu avant le match ?
q = pl[(pl.date > "2025-08-01") & (pl.proj > 0)]
st = q[q.gameStarted == 1]
print("\nPROJ titulaires n", len(st), "corr score", st[["proj", "score"]].corr().iloc[0, 1].round(3), "par poste", st.groupby("pos").apply(lambda x: round(x.proj.corr(x.score), 3)).to_dict())
print("moyenne proj/score titulaires", st.proj.mean().round(1), st.score.mean().round(1), "| remplaçants", q[(q.minsPlayed > 0) & (q.gameStarted == 0)][["proj", "score"]].mean().round(1).to_dict(), "| absents", q[q.minsPlayed == 0][["proj", "score"]].mean().round(1).to_dict(), "| proj=0 parmi titulaires", (pl[(pl.date > "2025-08-01") & (pl.gameStarted == 1)].proj == 0).mean())
print("proj quand but marqué / pas (même joueur)", (st.proj - st.groupby("j").proj.transform("mean")).groupby(st.goals > 0).mean().round(2).to_dict(), "score", (st.score - st.groupby("j").score.transform("mean")).groupby(st.goals > 0).mean().round(1).to_dict())
print(st.groupby(pd.cut(st.proj, [0, 30, 40, 45, 50, 55, 60, 70, 100])).score.agg(["size", "mean"]).round(1).T.to_string())
# 2. cotes -> buts attendus
g = pl[pl.w.notna() & pl.cs.notna() & pl.csa.notna()].drop_duplicates(["gid", "eq"]).copy()
print("\nCOTES équipes-matchs", len(g), "somme 1N2", (g.w + g.n + g.l).describe()[["mean", "min", "max"]].to_dict())
print("P(CS) implicite", (1 / g.cs).mean().round(3), "réel", (g.ga == 0).mean().round(3), "| victoire implicite", (g.w / (g.w + g.n + g.l)).mean().round(3), "réel", (g.gf > g.ga).mean().round(3))
K = np.arange(9)
def grille(a, b):
    M = np.outer(poisson.pmf(K, a), poisson.pmf(K, b)); return np.tril(M, -1).sum(), np.trace(M), np.triu(M, 1).sum()
def inverse(w, n, l, cs, csa, marge):
    s = w + n + l; w, n, l = w / s, n / s, l / s; c, ca = cs, csa
    def f(x):
        a, b = np.exp(x); q = grille(a, b)
        e = (q[0] - w) ** 2 + (q[1] - n) ** 2 + (q[2] - l) ** 2
        if c: e += .5 * (np.exp(-b) - 1 / c / marge) ** 2
        if ca: e += .5 * (np.exp(-a) - 1 / ca / marge) ** 2
        return e
    return np.exp(minimize(f, [.3, .2], method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-9}).x)
for marge in (1.0, 1.05, 1.1, 1.15):
    v = np.array([inverse(a.w, a.n, a.l, a.cs, a.csa, marge) for a in g.itertuples()])
    dev = lambda y, mu: (2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu))).mean()
    print(f"marge {marge}: buts prévus {v[:,0].mean():.3f}/{v[:,1].mean():.3f} réels {g.gf.mean():.3f}/{g.ga.mean():.3f} déviance {dev(g.gf.values, v[:,0]):.4f}")
v = np.array([(-np.log(1 / a.csa), -np.log(1 / a.cs)) for a in g.itertuples()])
print("ancien calcul du site (CS seul):", v[:, 0].mean().round(3), "déviance", dev(g.gf.values, v[:, 0]).round(4), "| constante", dev(g.gf.values, np.full(len(g), g.gf.mean())).round(4))
print("cs/w exemples", g[["eq", "adv", "w", "n", "l", "cs", "csa", "gf", "ga"]].tail(6).to_string())
