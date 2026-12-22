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
