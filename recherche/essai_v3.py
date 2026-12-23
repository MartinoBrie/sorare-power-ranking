import sys, warnings, os, time; warnings.filterwarnings("ignore"); sys.path.insert(0, ".")
from modele.score import *
T0 = time.time()
if len(sys.argv) > 1: d = pd.read_pickle(sys.argv[1])
else: d = pd.read_pickle("cache/d.pkl")
if os.environ.get("BZ") and os.path.exists("cache/bz2.json"):
    from modele import bzzoiro as Z; from modele.base import *
    d0 = sorare("cache/liste.json"); p, M0 = fpl(); r = relier(d0, p); d, ca, cb = preparer(d0, p, r, json.load(open("cache/bz2.json"))); print("RES vrais xG", round(d[d.comp.isin(GRANDS)].xgb.notna().mean(), 3))
MO0 = "2026-01"; print("RES lignes", len(d), "sélections", int((~d.club).sum()), "amicaux", int((d.comp == "friendlies").sum()), "dernier", d.date.max())
def garde(V): V = V[V.prim & V.comp.isin(GRANDS) & (V.gameStarted == 1) & (V.date > "2025-08-01") & V.lf.notna()].sort_values("date").copy(); V["mois"] = V.date.dt.strftime("%Y-%m"); return V.set_index(["slug", "gid"], drop=False).rename_axis(["s_", "g_"])
def marche(V, f): return pd.concat([f(V[V.mois < x], V[V.mois == x]) for x in sorted(V.mois.unique()) if x >= MO0])
V0 = garde(variables(d, ajuste=True)); REF = marche(V0, lambda a, b: mecanique(a, b, **CFG)); REF["sem"] = REF.date.dt.strftime("%G-%V")
def lig(k, u=slice(None)):
    k = k.assign(sem=k.date.dt.strftime("%G-%V")); y = (k.pos_dec > 0).astype(float); m = k.pos != "Goalkeeper"; q = k.pdec.clip(.005, .995); top = k.groupby(["sem", "pos"]).apply(lambda t: t.nlargest(max(1, len(t) // 10), "pred").score.mean()).mean()
    return f"corr {np.corrcoef(k.pred, k.score)[0,1]:.4f} RMSE {np.sqrt(((k.pred-k.score)**2).mean()):.3f} MAE {(k.pred-k.score).abs().mean():.3f} top10% {top:.2f} logloss déc {-(y*np.log(q)+(1-y)*np.log(1-q))[m].mean():.4f}"
def bilan(n, k, complet=False):
    ix = REF.index.intersection(k.index); a, b = REF.loc[ix], k.loc[ix]; e = pd.DataFrame({"s": a["sem"].values, "d": ((a.pred - a.score) ** 2 - (b.pred - b.score) ** 2).values}).groupby("s").d.agg(["sum", "size"]); r = np.random.default_rng(0); bo = [(lambda z: z["sum"].sum() / z["size"].sum())(e.iloc[r.integers(0, len(e), len(e))]) for _ in range(500)]
    print(f"RES {n:30s} n={len(ix)} {lig(b)} | gain MSE {e['sum'].sum()/e['size'].sum():+.2f} [{np.quantile(bo,.05):+.2f};{np.quantile(bo,.95):+.2f}] {time.time()-T0:.0f}s", flush=True)
    if complet:
        for l, m in [(q, b.pos == q) for q in PO] + [(c, b.comp == c) for c in GRANDS if (b.comp == c).any()]: print("RES      ", l[:16].ljust(16), "ancien", lig(a[m.values]), "\nRES      ", " " * 16, "nouveau", lig(b[m.values]))
    return b
bilan("ancien modèle", REF)
z = REF[REF.proj > 0]; print("RES projection Sorare", len(z), "corr", round(np.corrcoef(z.proj, z.score)[0, 1], 4), "| ancien sur les mêmes", round(np.corrcoef(z.pred, z.score)[0, 1], 4), "| L15", round(np.corrcoef(z.f_l15, z.score)[0, 1], 4))
V1 = garde(variables(d[d.club & (d.comp != "friendlies")].reset_index(drop=True), ajuste=True)); bilan("ancien, club seulement", marche(V1, lambda a, b: mecanique(a, b, **CFG)))
eff = effets(contexte(d), pd.Timestamp(MO0 + "-01", tz="UTC")); print("RES effets", {q: dict(zip(CTX, v.round(2))) for q, v in eff.items()})
def fait(**k):
    f = {**REG, **k}; W = garde(voisins(etats(d, eff, **f), **f)); return W, f

if "b_market_value_eur" in d:
    v = d[d.b_market_value_eur > 0].groupby("slug").b_market_value_eur.agg(["nunique", "size"]); print("RES valeur marchande : joueurs", len(v), "valeurs différentes en moyenne", v["nunique"].mean().round(2), "remplissage", {c: round(d["b_" + c][d.xgb.notna()].notna().mean(), 2) for c in ING})

W, f = fait(); m = lambda **k: marche(W, lambda a, b: predit(a, b, **{**f, "ingr": False, "gbm": False, **k}))
print("RES colonnes", len(W)); R = {}
for x in (0., .5, 1.): R[x] = m(mix=x); bilan(f"décisif mélange {x}", R[x])
bilan("mix .5 kaa 3", m(kaa=3)); bilan("mix .5 elas 1.15", m(eliss=1.15)); K = m(gbm=True, kaa=4); bilan("simulation finale", K); D_ = K.copy(); D_["pred"] = K.dir; bilan("arbres directs", D_)
Z_ = pd.DataFrame({"a": REF.pred.reindex(K.index), "s": K.pred, "g": K.dir, "y": K.score, "pos": K.pos, "date": K.date}).dropna(); av = Z_.date < "2026-08-01"
for q in PO:
    z = Z_[Z_.pos == q]; u = z.date < "2026-08-01"; best = []
    for a in np.arange(0, 1.01, .1):
        for g in np.arange(0, 1.01 - a, .1): p_ = a * z.a + g * z.g + (1 - a - g) * z.s; best.append((((p_ - z.y) ** 2)[u].mean(), ((p_ - z.y) ** 2)[~u].mean(), round(a, 1), round(g, 1)))
    best.sort(); print("RES poids", q, "ancien/arbres choisis avant août", best[0][2:], "MSE", round(best[0][0], 2), "saison", round(best[0][1], 2), "| meilleur saison", min(best, key=lambda t: t[1])[1:], "| ancien seul", round(((z.a - z.y) ** 2)[~u].mean(), 2))
F2 = K.copy(); gk = K.pos == "Goalkeeper"; za = REF.pred.reindex(K.index); F2["pred"] = np.where(gk, .7 * za + .3 * K.dir, .3 * za + .4 * K.pred + .3 * K.dir); F2["pred"] = F2.pred.fillna(K.pred); bilan("MÉLANGE FINAL", F2, True)
F3 = F2.copy(); F3["pred"] = np.where(F2.pred > 50, 50 + (F2.pred - 50) * 1.07, F2.pred); bilan("étiré", F3)
REF0 = REF; s2 = REF.date >= "2026-08-01"; REF = REF[s2]; bilan("saison en cours : ancien", REF); bilan("saison en cours : final", F2[F2.date >= "2026-08-01"], True); REF = REF0
pr = REF.proj; b_ = F2.copy(); ok = pr.reindex(b_.index) > 0; print("RES + projection Sorare", {w: round(np.corrcoef((1 - w) * b_.pred[ok] + w * pr.reindex(b_.index)[ok], b_.score[ok])[0, 1], 4) for w in (0, .05, .1, .2)})
q_ = F2[~gk]; print("\n".join("RES " + x for x in q_.assign(t=pd.cut(q_.pdec, [0, .1, .2, .3, .4, .5, .6, 1]), y=(q_.pos_dec > 0)).groupby("t").agg(n=("y", "size"), prevu=("pdec", "mean"), reel=("y", "mean")).round(3).to_string().split("\n"))); K2 = F2
C = K2.reset_index(drop=True); A = REF.loc[K2.index].reset_index(drop=True)
for n, m in (("remplaçant habituel (<40 %)", C.f_part.fillna(0) < .4), ("titulaire habituel (>=80 %)", C.f_part >= .8), ("moins de 8 titus vues", C.f_n < 8), ("nouveau club (<5 matchs)", C.f_ici < 5), ("retour après 25 j", C.f_repos > 25)):
    print(f"RES {n:30s} n={m.sum()} réel {C.score[m].mean():.1f} | L15 {C.f_l15[m].mean():.1f} | ancien {A.pred[m].mean():.1f} corr {np.corrcoef(A.pred[m],A.score[m])[0,1]:.3f} | nouveau {C.pred[m].mean():.1f} corr {np.corrcoef(C.pred[m],C.score[m])[0,1]:.3f}")
C["t"] = pd.cut(C.pred, [0, 40, 45, 50, 55, 60, 65, 100]); print("\n".join("RES " + x for x in C.groupby("t").agg(n=("score", "size"), prevu=("pred", "mean"), reel=("score", "mean")).round(1).to_string().split("\n")))
