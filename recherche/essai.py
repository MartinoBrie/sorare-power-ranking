import sys, warnings, itertools; warnings.filterwarnings("ignore"); sys.path.insert(0, "recherche")
from modele import *
from scipy.stats import spearmanr
d = sorare(); p, m = fpl(); r = relier(d, p); d, ca, cb = preparer(d, p, r); d.to_pickle("cache/d.pkl")
print("prix FPL", d[(d.comp == "premier-league-gb-eng") & (d.minsPlayed > 0) & (d.date > "2025-08-10")].prix.notna().mean().round(3))
from buts import forces
from datetime import timedelta
PO = ["Goalkeeper", "Defender", "Midfielder", "Forward"]
W = {"Goalkeeper": (30, 20, 20, 30), "Defender": (35, 25, 20, 20), "Midfielder": (40, 30, 25, 5), "Forward": (40, 30, 30, 0)}
cap = lambda x: np.clip(x, 0, 100)
def actuel(t, a="f_l5", b="f_l15"):
    w = np.array([W[q] for q in t.pos]) / 100; la, lf = -np.log(1 / t.cs), -np.log(1 / t.csa)
    return w[:, 0] * t[a] + w[:, 1] * t[b] + w[:, 2] * cap(50 + 20 * (lf - la)) + w[:, 3] * cap(100 / t.cs * 50 / 28)
def mecanique(tr, te, kx=6, kaa=5, h=12, prix=False, kaut=40, elas=1.0, melange=0):
    out = []
    for q in PO:
        a, b = tr[tr.pos == q], te[te.pos == q].copy()
        if b.empty: continue
        def prior(n):
            y, e = a["f_" + n] / a[f"f_{n}_e"].clip(lower=.5), a[f"f_{n}_e"]; m0 = (y * e).sum() / e.sum()
            if not prix: return lambda t: np.full(len(t), m0)
            c = a.prix.notna(); z = (a.prix[c] - 5.5).values; A = np.column_stack([np.ones(c.sum()), z, z ** 2]); w = np.sqrt(e[c].values); be = np.linalg.lstsq(A * w[:, None], y[c].values * w, rcond=None)[0]
            return lambda t: np.clip(np.where(t.prix.notna(), be[0] + be[1] * (t.prix.fillna(5.5) - 5.5) + be[2] * (t.prix.fillna(5.5) - 5.5) ** 2, m0), .2 * m0, 4 * m0 + .02)
        PR = {n: prior(n) for n in ("xg", "xa")}
        taux = lambda t, n: (t["f_" + n] + kx * PR[n](t)) / (t[f"f_{n}_e"] + kx)
        lam = lambda t, n: taux(t, n) * t.f_min_s / 90 * (t.lf / MOY) ** elas
        lp, lpa = 0, 0
        for n, y in (("xg", "goals"), ("xa", "goalAssist")): c = a[y].sum() / lam(a, n).sum(); lp = lp + c * lam(b, n)
        o0 = a.f_aut.sum() / a.f_aut_e.sum(); lp = lp + (b.f_aut + kaut * o0) / (b.f_aut_e + kaut) * b.f_min_s / 90; ln = np.full(len(b), a.neg_dec.mean())
        H = f"f_aa{h}"; m0 = a[H].sum() / a[H + "_e"].sum(); base = lambda t: (t[H] + kaa * m0) / (t[H + "_e"] + kaa)
        X = lambda t: np.column_stack([np.ones(len(t)), base(t), t.lf - MOY, t.la - MOY]); Rg = np.diag([1e-6, 1e-6, 15, 15.])
        c = np.linalg.solve(X(a).T @ X(a) + Rg, X(a).T @ a.aa); sd = (a.aa - X(a) @ c).std(); ea = X(b) @ c
        if q == "Goalkeeper":
            z = a.cleanSheet60.mean() / np.exp(-a.la).mean(); lp = -np.log(1 - np.clip(np.exp(-b.la) * z, .01, .9)); ln = ln + (1 - poisson.cdf(2, b.la))
        b["pred"], b["pdec"] = esperance(lp, ln, ea, sd); b["eaa"], b["ldec"] = ea, lp; out.append(b)
    return pd.concat(out).loc[te.index]
def suite(V, f, mois):
    R = []
    for x in mois:
        te, tr = V[V.mois == x], V[V.mois < x]; R.append(te.assign(P=f(tr, te)))
    return pd.concat(R)
def note(R, c="P"):
    rho = [spearmanr(t[c], t.score)[0] for _, t in R.groupby(["sem", "pos"]) if len(t) >= 12]
    top = [t.nlargest(3, c).score.mean() - t.score.mean() for _, t in R.groupby(["sem", "pos"]) if len(t) >= 12]
    return dict(corr=np.corrcoef(R[c], R.score)[0, 1], poste=np.mean([np.corrcoef(t[c], t.score)[0, 1] for _, t in R.groupby("pos")]), rang=np.mean(rho), top3=np.mean(top), MAE=np.abs(R[c] - R.score).mean())
def jeu(**k):
    V = variables(d, **k); V = V[(V.comp == "premier-league-gb-eng") & (V.gameStarted == 1) & (V.date > "2025-08-01") & V.lf.notna()].sort_values("date").copy()
    V["sem"] = V.date.dt.strftime("%G-%V") + np.where(V.date.dt.dayofweek.isin([1, 2, 3]), "m", "w"); V["mois"] = V.date.dt.strftime("%Y-%m"); return V
DEV = ["2026-02", "2026-03", "2026-04", "2026-05"]; HOLD = ["2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]
V = jeu(ajuste=True)
# forces d'équipes apprises des cotes : le jour même, et 7 jours plus tôt (gameweeks suivantes)
M = d[(d.comp == "premier-league-gb-eng") & (d.dom == 1) & d.lf.notna()].drop_duplicates("gid").rename(columns={"eq": "hn", "adv": "an"})[["jour", "hn", "an", "lf", "la"]]
for nom, recul in (("0", 0), ("7", 7)):
    E = {}; out = []
    for j, e, a, dom in zip(V.jour, V["eq"], V.adv, V.dom):
        if j not in E:
            try: E[j] = forces(M[M.jour < j - timedelta(days=recul)], j, 90, 3, ("lf", "la")) if (M.jour < j - timedelta(days=recul)).sum() > 30 else None
            except Exception: E[j] = None
        try: x = E[j](e, a) if dom else E[j](a, e)[::-1]
        except Exception: x = (np.nan, np.nan)
        out.append(x)
    V["ff" + nom], V["fa" + nom] = [x[0] for x in out], [x[1] for x in out]
print("forces dispo", V.ff0.notna().mean().round(3), V.ff7.notna().mean().round(3))
CFG = dict(kx=6, kaa=10, h=20, prix=True)
def avec(V, a, b):
    U = V.copy(); U["lf"], U["la"] = a.fillna(V.lf), b.fillna(V.la); return U
g = lambda x, y, w: np.exp(w * np.log(x) + (1 - w) * np.log(y))
def pile(cols):
    def f(tr, te):
        # apprend le mélange sur des prévisions elles-mêmes hors échantillon
        ms = sorted(tr.mois.unique()); In = [tr[tr.mois == x].assign(P=mecanique(tr[tr.mois < x], tr[tr.mois == x], **CFG).pred) for x in ms if (tr.mois < x).sum() > 700]
        P = mecanique(tr, te, **CFG).pred
        if not In: return P
        A = pd.concat(In); X = lambda t, p: np.column_stack([np.ones(len(t)), p - 50] + [t[c] - 50 for c in cols]); XA = X(A, A.P); w = np.linalg.solve(XA.T @ XA + np.diag([1e-6, 1e-6] + [3e3] * len(cols)), XA.T @ (A.score - 50)); f.w = w.round(2); return pd.Series(50 + X(te, P) @ w, index=te.index)
    return f
C = {"formule actuelle du site": (V, lambda a, b: actuel(b, "f_l5z", "f_l15")), "même formule, absences exclues": (V, lambda a, b: actuel(b)), "projection Sorare": (V, lambda a, b: b.proj), "moyenne L15": (V, lambda a, b: b.f_l15),
     "modèle": (V, lambda a, b: mecanique(a, b, **CFG).pred), "modèle, cotes+forces 50/50": (avec(V, g(V.lf, V.ff0, .5), g(V.la, V.fa0, .5)), lambda a, b: mecanique(a, b, **CFG).pred),
     "modèle, forces à 7 jours (sans cotes)": (avec(V, V.ff7, V.fa7), lambda a, b: mecanique(a, b, **CFG).pred), "modèle, aucun effet de match": (V.assign(lf=MOY, la=MOY), lambda a, b: mecanique(a, b, **CFG).pred),
     "modèle + moyenne du joueur": (V, pile(["f_smoy"])), "modèle + projection": (V, pile(["proj"])), "modèle + les deux": (V, pile(["f_smoy", "proj"]))}
for t, mo in (("RÉGLAGE printemps", DEV), ("EXAMEN automne (jamais utilisé)", HOLD)):
    S = {n: suite(U, f, mo) for n, (U, f) in C.items()}; b = S["modèle"]; print("\n" + t, len(b), "titularisations", b["sem"].nunique(), "journées"); print(pd.DataFrame({n: note(x) for n, x in S.items()}).T.round(4).to_string())
    G = {s: i.index for s, i in b.groupby("sem")}; ks = list(G); rng = np.random.default_rng(1); y = b.score
    for ref in ("formule actuelle du site", "même formule, absences exclues", "projection Sorare"):
        D = []
        for _ in range(500):
            ix = np.concatenate([G[k] for k in rng.choice(ks, len(ks))]); D.append(np.corrcoef(b.P[ix], y[ix])[0, 1] - np.corrcoef(S[ref].P[ix], y[ix])[0, 1])
        print(f"  gain contre {ref}: {np.mean(D):.3f}  intervalle 95 % [{np.percentile(D, 2.5):.3f} ; {np.percentile(D, 97.5):.3f}]")
for q in PO:
    print(q, {n: round(np.corrcoef(x[x.pos == q].P, x[x.pos == q].score)[0, 1], 3) for n, x in S.items()})
k = pd.concat([mecanique(V[V.mois < x], V[V.mois == x], **CFG) for x in DEV + HOLD]); f = k[k.pos.isin(["Midfielder", "Forward"])]
print("\nCALIBRATION décisif milieux/attaquants"); print(f.assign(y=f.pos_dec > 0).groupby(pd.cut(f.pdec, [0, .1, .15, .2, .25, .3, .35, .4, .5, 1])).agg(n=("y", "size"), prevu=("pdec", "mean"), reel=("y", "mean")).round(3).to_string())
y = (f.pos_dec > 0).astype(float); br = lambda p: ((p - y) ** 2).mean(); print("Brier modèle", br(f.pdec).round(4), "constante par poste", br(f.groupby("pos").pos_dec.transform(lambda x: (x > 0).mean())).round(4), "fréquence passée du joueur seule: voir base")
print(k.groupby(pd.qcut(k.pred, 10)).agg(prevu=("pred", "mean"), reel=("score", "mean"), haut=("score", lambda x: (x >= 60).mean()), n=("score", "size")).round(2).to_string())
last = k[k.mois == "2026-12"].sort_values("pred", ascending=False)[["nom", "eq", "adv", "pos", "lf", "la", "eaa", "pdec", "pred", "score"]]; print(last.head(15).round(2).to_string())
