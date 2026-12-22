import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "recherche")
from modele import *
d = sorare(); p, m = fpl(); r = relier(d, p); d, ca, cb = preparer(d, p, r)
V = variables(d, ajuste=True); V = V[(V.comp == "premier-league-gb-eng") & (V.gameStarted == 1) & (V.date > "2025-08-01") & V.lf.notna()].sort_values("date").copy(); V["mois"] = V.date.dt.strftime("%Y-%m")
MO = [x for x in sorted(V.mois.unique()) if x >= "2026-02"]
k = pd.concat([mecanique(V[V.mois < x], V[V.mois == x], **CFG) for x in MO]); h = k[k.mois >= "2026-08"]
for n, t in (("tout", k), ("automne", h)): print("FINAL", n, len(t), "corr", np.corrcoef(t.pred, t.score)[0, 1].round(4), "MAE", np.abs(t.pred - t.score).mean().round(3), "moyennes", t.pred.mean().round(2), t.score.mean().round(2))
print(k.groupby(pd.cut(k.haut, [0, .1, .15, .2, .25, .3, .35, .4, .5, 1])).agg(n=("haut", "size"), prevu=("haut", "mean"), reel=("score", lambda x: (x >= 60).mean())).round(3).to_string())
print(k.groupby("pos").agg(n=("haut", "size"), prevu=("haut", "mean"), reel=("score", lambda x: (x >= 60).mean()), e=("pred", "mean"), s=("score", "mean"), sd=("pred", "std")).round(3).to_string())
print("peu de matchs", k.groupby(pd.cut(k.f_n, [0, 3, 8, 20, 200])).agg(n=("pred", "size"), prevu=("pred", "mean"), reel=("score", "mean")).round(1).to_string())
g = k[k.pos == "Goalkeeper"]; print("clean sheet gardiens"); print(g.groupby(pd.cut(g.pdec, [0, .15, .25, .35, .45, 1])).agg(n=("pdec", "size"), prevu=("pdec", "mean"), reel=("cleanSheet60", "mean")).round(3).to_string())

W = {"Goalkeeper": (30, 20, 20, 30), "Defender": (35, 25, 20, 20), "Midfielder": (40, 30, 25, 5), "Forward": (40, 30, 30, 0)}
def site(t):
    w = np.array([W[q] for q in t.pos]) / 100; la, lf = -np.log(1 / t.cs), -np.log(1 / t.csa); c = lambda x: np.clip(x, 0, 100)
    return w[:, 0] * t.f_l5z + w[:, 1] * t.f_l15 + w[:, 2] * c(50 + 20 * (lf - la)) + w[:, 3] * c(100 / t.cs * 50 / 28)
k["S"] = site(k); k["sem"] = k.date.dt.strftime("%G-%V") + np.where(k.date.dt.dayofweek.isin([1, 2, 3]), "m", "w"); cc = lambda t, c: np.corrcoef(t[c], t.score)[0, 1]
for nom, t in (("automne", k[k.mois >= "2026-08"]), ("tout", k)):
    print("BILAN", nom, {c: round(cc(t, c), 4) for c in ("pred", "S", "proj", "f_l15")}, {q: (round(cc(x, "pred"), 3), round(cc(x, "S"), 3), round(cc(x, "proj"), 3)) for q, x in t.groupby("pos")})
    G = {s: x for s, x in t.groupby("sem")}; ks = list(G); rng = np.random.default_rng(1); B = [pd.concat([G[z] for z in rng.choice(ks, len(ks))]) for _ in range(400)]
    for c in ("S", "proj"): D = [cc(b, "pred") - cc(b, c) for b in B]; print("  écart", c, np.mean(D).round(3), np.percentile(D, [2.5, 97.5]).round(3))
    mk = lambda c: np.mean([x.nlargest(1, c).score.mean() - x.score.mean() for _, x in t.groupby(["sem", "pos"]) if len(x) >= 12]); print("  meilleur choix par poste et journée, gain sur la moyenne", {c: round(mk(c), 1) for c in ("pred", "S", "proj")})
    m5 = lambda c: np.mean([x.nlargest(5, c).score.mean() - x.score.mean() for _, x in t.groupby(["sem", "pos"]) if len(x) >= 12]); print("  5 meilleurs", {c: round(m5(c), 1) for c in ("pred", "S", "proj")})
