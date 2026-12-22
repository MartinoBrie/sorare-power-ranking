import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, ".")
from modele.modele import *
from modele import titulaire as T
d, r, M = (pd.read_pickle("cache/%s.pkl" % n) for n in "drm")
ex = T.exemples(d, r, M).sort_values("date").reset_index(drop=True); ex["mois"] = ex.date.dt.strftime("%Y-%m"); R = []
for m in sorted(ex.mois.unique()):
    a, b = ex[ex.mois < m], ex[ex.mois == m]
    if len(a) > 1500: w = T.apprendre(T.variables_t(a[T.NOMS[:5]], a.chance), a.y.values); R.append(b.assign(p=T.predire(T.variables_t(b[T.NOMS[:5]], b.chance), w)))
R = pd.concat(R); br = lambda p: ((p - R.y) ** 2).mean()
print("TITULAIRES", len(R), "Brier modèle", br(R.p).round(4), "| 10 derniers", br(R.dix).round(4), "| 10 derniers x dispo", br(R.dix * R.chance / 100).round(4), "| constante", br(R.y.mean()).round(4))
for n, p in (("modèle", R.p), ("10 derniers", R.dix)): print(n, "au seuil 60 % : titulaires parmi affichés", R.y[p >= .6].mean().round(3), "| titulaires gardés", (p[R.y == 1] >= .6).mean().round(3))
print(R.groupby(pd.cut(R.p, np.linspace(0, 1, 11))).agg(n=("y", "size"), prevu=("p", "mean"), reel=("y", "mean")).round(3).to_string())
V = variables(d, ajuste=True); V = V[V.prim & V.comp.isin(GRANDS) & (V.gameStarted == 1) & (V.date > "2025-08-01") & V.lf.notna()].sort_values("date").copy(); V["mois"] = V.date.dt.strftime("%Y-%m")
MO = [x for x in sorted(V.mois.unique()) if x >= "2026-03"]; k = pd.concat([mecanique(V[V.mois < x], V[V.mois == x], **CFG) for x in MO]); c = lambda t, a: round(np.corrcoef(t[a], t.score)[0, 1], 3)
print("SCORES par championnat"); print(pd.DataFrame({l: {"n": len(t), "modèle": c(t, "pred"), "projection Sorare": c(t[t.proj > 0], "proj"), "L15": c(t, "f_l15"), "prévu": t.pred.mean(), "réel": t.score.mean(), "MAE": (t.pred - t.score).abs().mean()} for l, t in [*k.groupby("comp"), ("tout", k)]}).T.round(3).to_string())
u = k[k.comp == GRANDS[0]]; s = V[V.comp == GRANDS[0]]; z = pd.concat([mecanique(s[s.mois < x], s[s.mois == x], **CFG) for x in MO]); print("PL : appris sur 4 championnats", c(u, "pred"), "| PL seule", c(z, "pred"))
f = k[k.pos != "Goalkeeper"]; print(f.assign(y=f.pos_dec > 0).groupby(pd.cut(f.pdec, [0, .1, .2, .3, .4, .5, 1])).agg(n=("y", "size"), prevu=("pdec", "mean"), reel=("y", "mean")).round(3).to_string())
