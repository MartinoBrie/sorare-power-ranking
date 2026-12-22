import sys, warnings, os; warnings.filterwarnings("ignore"); sys.path.insert(0, ".")
from modele.modele import *
from modele import bzzoiro as Z
C = Z.charger(); print("RES cache", len(C))
d0 = sorare("cache/liste.json"); p, M0 = fpl(); r = relier(d0, p)
da, *_ = preparer(d0, p, r); db, ca, cb = preparer(d0, p, r, C); print("RES poids estimés", ca.round(3), cb.round(3))
t = db[db.xgb.notna() & (db.minsPlayed > 0) & db.prim]
for c, x in t.groupby("comp"):
    if len(x) > 400: print("RES", c, len(x), "corr xG estimé/vrai", round(x.xgs.corr(x.xg), 3), "xA", round(x.xas.corr(x.xa), 3), "| buts", int(x.goals.sum()), "xG", round(x.xg.sum(), 1), "| passes", int(x.goalAssist.sum()), "xA", round(x.xa.sum(), 1), flush=True)
def V_(d, **k):
    V = variables(d, ajuste=True, **k); V = V[V.prim & V.comp.isin(GRANDS) & (V.gameStarted == 1) & (V.date > "2025-08-01") & V.lf.notna()].sort_values("date").copy(); V["mois"] = V.date.dt.strftime("%Y-%m"); return V
def P(V, **k):
    f = {**CFG, **k}; return pd.concat([mecanique(V[V.mois < x], V[V.mois == x], **f) for x in sorted(V.mois.unique()) if x >= "2026-01"]).sort_index()
def note(k): return k.assign(y=(k.pos_dec > 0).astype(float), q=k.pdec.clip(.005, .995))
R = {"actuel": P(V_(da))}; ref = note(R["actuel"])
def bilan(n, k):
    k = note(k).loc[ref.index]; f = k.pos != "Goalkeeper"; L = lambda t: -(t.y * np.log(t.q) + (1 - t.y) * np.log(1 - t.q)); rng = np.random.default_rng(0)
    for l in GRANDS + ["tout"]:
        m = f if l == "tout" else f & (k.comp == l); a, b = ref[m], k[m]; u = b.goals + b.goalAssist
        dl = (L(a) - L(b)).values; ds = (np.abs(a.pred - a.score) - np.abs(b.pred - b.score)).values; bo = [dl[rng.integers(0, len(dl), len(dl))].mean() for _ in range(600)]
        print(f"RES {n:26s} {l:22s} n={len(b)} logloss {L(b).mean():.4f} gain {1000*dl.mean():+.2f}e-3 [{1000*np.quantile(bo,.05):+.2f};{1000*np.quantile(bo,.95):+.2f}] | brier {((b.q-b.y)**2).mean():.4f} | corr déc {np.corrcoef(b.q,b.y)[0,1]:.4f} | score corr {np.corrcoef(b.pred,b.score)[0,1]:.4f} MAE {np.abs(b.pred-b.score).mean():.3f} gain {ds.mean():+.3f}", flush=True)
bilan("actuel", R["actuel"])
Vb = V_(db); R["vrais xG"] = P(Vb); bilan("vrais xG", R["vrais xG"])
for kx in (3, 10): bilan(f"vrais xG kx={kx}", P(Vb, kx=kx))
for h in (12, 35):
    W = V_(db, hl=dict(xg=h, xa=h, aa=12)); bilan(f"vrais xG hl={h}", P(W))
k = note(R["vrais xG"]); k = k[k.pos != "Goalkeeper"]
print("RES calibration"); print("\n".join("RES " + x for x in k.groupby(pd.cut(k.q, [0, .1, .2, .3, .4, .5, 1])).agg(n=("y", "size"), prevu=("q", "mean"), reel=("y", "mean")).round(3).to_string().split("\n")))
