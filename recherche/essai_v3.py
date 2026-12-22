import sys, warnings, os, time; warnings.filterwarnings("ignore"); sys.path.insert(0, ".")
from modele.score import *
T0 = time.time()
if len(sys.argv) > 1: d = pd.read_pickle(sys.argv[1])
else: d = pd.read_pickle("cache/d.pkl")
if os.environ.get("BZ") and os.path.exists("cache/bz.json"):
    from modele import bzzoiro as Z; from modele.base import *
    d0 = sorare("cache/liste.json"); p, M0 = fpl(); r = relier(d0, p); d, ca, cb = preparer(d0, p, r, json.load(open("cache/bz.json"))); print("RES vrais xG", round(d[d.comp.isin(GRANDS)].xgb.notna().mean(), 3))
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
W, f = fait(); K = marche(W, lambda a, b: predit(a, b, **{**f, "gbm": False})); bilan("v3 simulation", K); K2 = bilan("v3 simulation + arbres", marche(W, lambda a, b: predit(a, b, **f)), True)
C = K2.reset_index(drop=True); A = REF.loc[K2.index].reset_index(drop=True)
for n, m in (("remplaçant habituel (<40 %)", C.f_part < .4), ("titulaire habituel (>=80 %)", C.f_part >= .8), ("moins de 8 titus vues", C.f_n < 8), ("nouveau club (<5 matchs)", C.f_ici < 5), ("retour après 25 j", C.f_repos > 25)):
    print(f"RES {n:30s} n={m.sum()} réel {C.score[m].mean():.1f} | L15 {C.f_l15[m].mean():.1f} | ancien {A.pred[m].mean():.1f} corr {np.corrcoef(A.pred[m],A.score[m])[0,1]:.3f} | nouveau {C.pred[m].mean():.1f} corr {np.corrcoef(C.pred[m],C.score[m])[0,1]:.3f}")
C["t"] = pd.cut(C.pred, [0, 40, 45, 50, 55, 60, 65, 100]); print("\n".join("RES " + x for x in C.groupby("t").agg(n=("score", "size"), prevu=("pred", "mean"), reel=("score", "mean")).round(1).to_string().split("\n")))
if len(sys.argv) < 3:
    for n, k in {"AA non corrigé": dict(ajuste="rien"), "AA corrigé des cotes seules": dict(ajuste="cotes"), "autres compét. 0.3": dict(autre=.3), "autres compét. 1": dict(autre=1.), "europe .6": dict(euro=.6), "hx 35": dict(hx=35), "kopp 200": dict(kopp=200), "kopp 25": dict(kopp=25)}.items():
        Y, g = fait(**k); bilan(n, marche(Y, lambda a, b: predit(a, b, **{**g, "gbm": False})))
    for n, k in {"kaa 3": dict(kaa=3), "kaa 12": dict(kaa=12), "kx 3": dict(kx=3), "kx 12": dict(kx=12), "élasticité .8": dict(eliss=.8), "élasticité 1.15": dict(eliss=1.15)}.items(): bilan(n, marche(W, lambda a, b: predit(a, b, **{**f, **k, "gbm": False})))
