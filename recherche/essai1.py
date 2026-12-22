import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "recherche")
from modele import *
from scipy.stats import spearmanr
pd.set_option("display.width", 200, "display.max_columns", 40, "display.max_rows", 200)
d = sorare(); p, m = fpl(); r = relier(d, p); d, ca, cb = preparer(d, p, r)
j = d.xg.notna() & (d.minsPlayed > 0)
print("xG approché", ca.round(3), "corr", np.corrcoef(d.xg[j], d.xgs[j])[0, 1].round(3), "| xA approché", cb.round(3), "corr", np.corrcoef(d.xa[j], d.xas[j])[0, 1].round(3))
s = d[(d.minsPlayed > 0) & (d.comp == "premier-league-gb-eng")]
# structure du score
for lo, t in s.groupby(s.dec.round()): print("niveau", lo, "n", len(t), "score-niveau-aa", (t.score - t.dec - t.aa).describe()[["min", "50%", "max"]].round(1).to_dict(), "aa min", t.aa.min())
V = variables(d); V = V[(V.comp == "premier-league-gb-eng") & (V.gameStarted == 1) & (V.date > "2025-08-01")].copy()
V["sem"] = V.date.dt.strftime("%G-%V") + np.where(V.date.dt.dayofweek.isin([1, 2, 3]), "m", "w")
print("lignes", len(V), "avec cotes", V.lf.notna().sum())
# effets de contexte, par poste, sur l'AA et les actions décisives
V["aab"] = V.f_aa12 / V.f_aa12_e.clip(lower=.5)
for q, t in V[V.lf.notna()].groupby("pos"):
    X = np.column_stack([np.ones(len(t)), t.aab, t.lf - MOY, t.la - MOY, t.dom]); b, *_ = np.linalg.lstsq(X, t.aa, rcond=None); e = t.aa - X @ b
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * e.var()); print(q, "AA ~ 1, base, lf, la, dom", b.round(2), "t", (b / se).round(1), "R2", round(1 - e.var() / t.aa.var(), 3))
    print("   décisif/match", t.pos_dec.mean().round(3), "autres+", t.autre_pos.mean().round(3), "négatifs", t.neg_dec.mean().round(3), "var score", t.score.var().round(0), "sd aa", e.std().round(1), "min", t.minsPlayed.mean().round(0))
# part de la variance du score due au joueur (plafond atteignable)
g = V.groupby("j").score; n = g.size(); k = n[n >= 8].index; t = V[V.j.isin(k)]; w = t.groupby("j").score.var().mean(); mm = t.groupby("j").score.agg(["mean", "size"])
print("variance totale", t.score.var().round(0), "intra-joueur", w.round(0), "entre joueurs vraie", (mm["mean"].var() - (w / mm["size"]).mean()).round(1))
V.to_pickle("cache/V.pkl"); d.to_pickle("cache/d.pkl")

# ---------- comparaison, semaine après semaine ----------
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
V = V[V.lf.notna()].sort_values("date").copy(); PO = ["Goalkeeper", "Defender", "Midfielder", "Forward"]
V["mois"] = V.date.dt.strftime("%Y-%m")
W = {"Goalkeeper": (30, 20, 20, 30), "Defender": (35, 25, 20, 20), "Midfielder": (40, 30, 25, 5), "Forward": (40, 30, 30, 0)}
cap = lambda x: np.clip(x, 0, 100)
def actuel(t, a="f_l5", b="f_l15"):
    w = np.array([W[q] for q in t.pos]) / 100; la, lf = -np.log(1 / t.cs), -np.log(1 / t.csa)
    return w[:, 0] * t[a] + w[:, 1] * t[b] + w[:, 2] * cap(50 + 20 * (lf - la)) + w[:, 3] * cap(100 / t.cs * 50 / 28)
def mecanique(tr, te, kx=6, kaa=5, h="f_aa12", det=False):
    out = []
    for q in PO:
        a, b = tr[tr.pos == q], te[te.pos == q].copy()
        if b.empty: continue
        r0 = {}
        for n in ("xg", "xa"): r0[n] = a["f_" + n].sum() / a[f"f_{n}_e"].sum()
        taux = lambda t, n: (t["f_" + n] + kx * r0[n]) / (t[f"f_{n}_e"] + kx)
        def lam(t): return [taux(t, n) * t.f_min_s / 90 * t.lf / MOY for n in ("xg", "xa")]
        ga, aa_ = lam(a); cg, cp = a.goals.sum() / ga.sum(), a.goalAssist.sum() / aa_.sum()
        gb, ab = lam(b); lp = cg * gb + cp * ab + a.autre_pos.mean(); ln = np.full(len(b), a.neg_dec.mean())
        m0 = a[h].sum() / a[h + "_e"].sum(); base = lambda t: (t[h] + kaa * m0) / (t[h + "_e"] + kaa)
        X = lambda t: np.column_stack([np.ones(len(t)), base(t), t.lf - MOY, t.la - MOY, t.dom])
        R = np.diag([1e-6, 1e-6, 8, 8, 8.]); c = np.linalg.solve(X(a).T @ X(a) + R, X(a).T @ a.aa); sd = (a.aa - X(a) @ c).std(); ea = X(b) @ c
        if q == "Goalkeeper":
            pcs = np.exp(-b.la) * a.cleanSheet60.mean() / np.exp(-a.la).mean(); lp = -np.log(1 - np.clip(pcs, .01, .9)); ln = ln + (1 - poisson.cdf(2, b.la))
        s, pd_ = esperance(lp, ln, ea, sd); b["pred"], b["pdec"], b["eaa"] = s, pd_, ea; out.append(b)
    o = pd.concat(out).loc[te.index]; return o if det else o.pred
FT = ["f_l5", "f_l15", "f_smoy", "lf", "la", "dom", "proj", "f_n", "f_min_s", "f_repos"]
def feats(t):
    X = t[FT].copy()
    for n in ("xg", "xa"): X[n] = t["f_" + n] / (t[f"f_{n}_e"] + 3)
    for h in (4, 12, 25): X[f"aa{h}"] = t[f"f_aa{h}"] / (t[f"f_aa{h}_e"] + 2)
    for q in PO: X[q] = (t.pos == q).astype(float)
    return X.fillna(X.median())
mois = [x for x in sorted(V.mois.unique()) if x >= "2026-02"]; R = []
for x in mois:
    te, tr = V[V.mois == x], V[V.mois < x]
    if len(tr) < 800: continue
    o = te[["j", "nom", "pos", "sem", "mois", "score", "dec", "proj", "f_l5", "f_l15", "f_smoy", "goals", "goalAssist", "pos_dec"]].copy()
    o["actuel"], o["actuel_z"] = actuel(te), actuel(te, "f_l5z", "f_l15z")
    k = mecanique(tr, te, det=True); o["meca"], o["pdec"] = k.pred, k.pdec
    # mélange : prévision mécanique + historique du score
    kt = []
    Xtr, Xte = feats(tr), feats(te); o["ridge"] = RidgeCV(np.logspace(0, 4, 15)).fit((Xtr - Xtr.mean()) / Xtr.std(), tr.score).predict((Xte - Xtr.mean()) / Xtr.std())
    o["boost"] = HistGradientBoostingRegressor(max_depth=3, learning_rate=.03, max_iter=150, min_samples_leaf=60, l2_regularization=10).fit(Xtr, tr.score).predict(Xte)
    R.append(o)
R = pd.concat(R); print("\nTEST", len(R), "titularisations,", R["sem"].nunique(), "journées", mois[0], "->", mois[-1])
R["melange"] = (R.meca + R.ridge) / 2
def bilan(R, noms):
    L = {}
    for n in noms:
        rho, top, topx = [], [], []
        for (s, q), t in R.groupby(["sem", "pos"]):
            if len(t) < 12: continue
            rho.append((s, spearmanr(t[n], t.score)[0])); k = t.nlargest(3, n); top.append((s, k.score.mean() - t.score.mean()))
        L[n] = {"corr": np.corrcoef(R[n], R.score)[0, 1], "corr/poste": np.mean([np.corrcoef(t[n], t.score)[0, 1] for _, t in R.groupby("pos")]), "rang": np.mean([a for _, a in rho]), "gain top3": np.mean([a for _, a in top]),
                "MAE": np.abs(R[n] - R.score).mean() if n in ("meca", "ridge", "boost", "melange", "proj", "f_smoy") else np.nan}
    return pd.DataFrame(L).T.round(3)
N = ["actuel", "actuel_z", "f_l5", "f_l15", "f_smoy", "proj", "meca", "ridge", "boost", "melange"]
print(bilan(R, N).to_string()); print("MAE d'une constante", np.abs(R.score - R.score.mean()).mean().round(3))
for q in PO: print(q); print(bilan(R[R.pos == q], ["actuel", "f_l15", "proj", "meca", "ridge", "melange"]).to_string())
for n in ("actuel", "proj", "f_l15"):
    D = []
    ss = R["sem"].unique(); rng = np.random.default_rng(0); G = {s: t for s, t in R.groupby("sem")}
    f = lambda c, t: np.corrcoef(t[c], t.score)[0, 1]
    for _ in range(300):
        t = pd.concat([G[s] for s in rng.choice(ss, len(ss))]); D.append(f("meca", t) - f(n, t))
    print("meca -", n, "corrélation", np.mean(D).round(3), "IC95", np.percentile(D, [2.5, 97.5]).round(3))
f = R[R.pos.isin(["Midfielder", "Forward"])]; y = (f.goals + f.goalAssist > 0)
print("\nP(décisif) calibration"); print(f.assign(y=f.pos_dec > 0).groupby(pd.cut(f.pdec, [0, .1, .15, .2, .25, .3, .4, .5, 1])).agg(n=("y", "size"), prevu=("pdec", "mean"), reel=("y", "mean")).round(3).to_string())
print(R.groupby(pd.qcut(R.meca, 8)).agg(prevu=("meca", "mean"), reel=("score", "mean"), n=("score", "size")).round(1).to_string())
