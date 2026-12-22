"""Prédit le score Sorare d'un titulaire à partir de ses composantes."""
from base import *
from scipy.stats import poisson
from scipy.optimize import minimize
K = np.arange(9)
MOY = 1.39
_c = {}
def lambdas(w, n, l, cs, csa, marge=1.1):
    """Cotes 1N2 + clean sheet -> buts attendus pour / contre (Poisson, marge retirée)."""
    k = (w, n, l, cs, csa)
    if k in _c: return _c[k]
    s = w + n + l; q = np.array([w, n, l]) / s
    def f(x):
        a, b = np.exp(x); M = np.outer(poisson.pmf(K, a), poisson.pmf(K, b))
        e = (np.tril(M, -1).sum() - q[0]) ** 2 + (np.trace(M) - q[1]) ** 2 + (np.triu(M, 1).sum() - q[2]) ** 2
        if cs == cs and cs: e += .5 * (np.exp(-b) - 1 / cs / marge) ** 2
        if csa == csa and csa: e += .5 * (np.exp(-a) - 1 / csa / marge) ** 2
        return e
    _c[k] = tuple(np.exp(minimize(f, [.3, .2], method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-9}).x)); return _c[k]

def preparer(d, p, r):
    d = d.copy(); d["jour"] = d.date.dt.date
    x = p.merge(r[["j", "player_code"]], on="player_code")[["j", "jour", "xg", "xa", "touches_opposition_box", "chances_created", "assists", "prix", "pen", "cpa"]].drop_duplicates(["j", "jour"])
    d = d.merge(x, on=["j", "jour"], how="left")
    d.loc[d.comp != "premier-league-gb-eng", ["xg", "xa"]] = np.nan
    ok = d.w.notna() & d.cs.notna() & d.csa.notna()
    u = d[ok].drop_duplicates(["gid", "eq"])
    L = {(a.gid, a.eq): lambdas(a.w, a.n, a.l, a.cs, a.csa) for a in u.itertuples()}
    v = [L.get((g, e), (np.nan, np.nan)) for g, e in zip(d["gid"], d["eq"])]
    d["lf"], d["la"] = [a for a, _ in v], [b for _, b in v]
    # xG / xA approchés depuis les statistiques Sorare, pour les matchs sans donnée xG
    j = d.xg.notna() & (d.minsPlayed > 0)
    d["npg"] = d.goals
    d["bco"] = d.bigChanceMissed + np.minimum(d.goals, 1)
    A = lambda t: np.column_stack([t.totalScoringAtt, t.ontargetScoringAtt, t.bigChanceMissed, t.penaltyTaken, t.goals])
    B = lambda t: np.column_stack([t.bigChanceCreated, t.setPieceTaken, t.successfulFinalThirdPasses.fillna(0), t.penAreaEntries.fillna(0), t.goalAssist])
    from scipy.optimize import nnls
    ca, cb = nnls(A(d[j]).astype(float), d.xg[j].values)[0], nnls(B(d[j]).astype(float), d.xa[j].values)[0]
    d["xgs"], d["xas"] = A(d) @ ca, B(d) @ cb
    d["pos_dec"] = d.goals + d.goalAssist + d.penaltyWon + d.assistPenaltyWon + d.clearanceOffLine + d.lastManTackle
    d["neg_dec"] = d.penaltyConceded + d.ownGoals + d.redCard + d.errorLeadToGoal
    d["autre_pos"] = d.penaltyWon + d.assistPenaltyWon + d.clearanceOffLine + d.lastManTackle
    return d.sort_values("date").reset_index(drop=True), ca, cb

BCTX = {"Goalkeeper": (2.4, 1.0), "Defender": (1.4, -7.7), "Midfielder": (3.6, -.8), "Forward": (2.5, .3)}
def variables(d, hl=dict(xg=20, xa=20, aa=12), poids_autre=.6, ajuste=False):
    """Pour chaque match : ce qu'on savait AVANT le coup d'envoi."""
    F = {}
    for j, t in d.groupby("j", sort=False):
        t = t.sort_values("date"); idx = t.index.values
        mins, start = t.minsPlayed.values, t.gameStarted.values
        ctx = np.nan_to_num(t.lf.values / MOY, nan=1.0); w0 = np.where(t.comp.values == "premier-league-gb-eng", 1, np.where(t.comp.values == "friendlies", 0, poids_autre))
        xg = np.where(t.xg.isna(), t.xgs, t.xg); xa = np.where(t.xa.isna(), t.xas, t.xa)
        bc = BCTX.get(t.pos.iloc[-1], (0, 0))
        aaj = t.aa.values - ajuste * (bc[0] * (np.nan_to_num(t.lf.values, nan=MOY) - MOY) + bc[1] * (np.nan_to_num(t.la.values, nan=MOY) - MOY))
        aut = t.autre_pos.values
        aa, sc, dec, jours = aaj, t.score.values, t.dec.values, t.date.values
        for i in range(len(t)):
            if start[i] != 1 and i < len(t) - 1: continue
            P = np.where(mins[:i] > 0)[0]
            if not len(P): F[idx[i]] = None; continue
            age = np.arange(len(P))[::-1]; T = P[start[P] == 1]; aT = np.arange(len(T))[::-1]
            e = lambda h, a=age: .5 ** (a / h)
            f = {}
            for n, y in (("xg", xg), ("xa", xa)):
                k = e(hl[n]) * w0[P]; f[n] = (k * y[P]).sum(); f[n + "_e"] = (k * mins[P] / 90 * ctx[P]).sum()
            for h in (4, 8, 12, 20, 35):
                k = .5 ** (aT / h) * w0[T]; f[f"aa{h}"] = (k * aa[T]).sum(); f[f"aa{h}_e"] = k.sum()
            k = .5 ** (np.arange(len(P))[::-1] / 40) * w0[P]; f["aut"] = (k * aut[P]).sum(); f["aut_e"] = (k * mins[P] / 90).sum()
            k = .5 ** (aT / 8); f["min_s"] = ((k * mins[T]).sum() + 3 * 80) / (k.sum() + 3)
            f["l5"], f["l15"] = sc[P[-5:]].mean(), sc[P[-15:]].mean()
            Q = np.arange(max(0, i - 15), i); f["l5z"], f["l15z"] = sc[Q[-5:]].mean(), sc[Q].mean()
            f["n"] = len(T); f["repos"] = (jours[i] - jours[P[-1]]) / np.timedelta64(1, "D")
            f["smoy"] = (sc[T].sum() + 5 * 50) / (len(T) + 5); f["sd"] = sc[P[-15:]].std()
            F[idx[i]] = f
    k = [i for i, f in F.items() if f]; return d.join(pd.DataFrame([F[i] for i in k], index=k).add_prefix("f_"), how="inner")

NIV = {-2: 5, -1: 15, 0: 35, 1: 60, 2: 70, 3: 80, 4: 90, 5: 100}
def esperance(lp, ln, aa, sd):
    """E[score] : niveau décisif (Poisson positifs - négatifs) + all-around, plafonné à 100."""
    lp, ln, aa = map(np.asarray, (lp, ln, aa)); out, pdec = np.zeros(len(lp)), 1 - np.exp(-lp)
    z = np.array([-1.5, -.7, 0, .7, 1.5]); pz = np.array([.13, .235, .27, .235, .13])
    for a in range(6):
        for b in range(3):
            q = poisson.pmf(a, lp) * poisson.pmf(b, ln); L = NIV[int(np.clip(a - b, -2, 5))]
            for zz, pp in zip(z, pz):
                v = aa + zz * sd
                out += q * pp * np.clip(L + (np.maximum(v, 0) if L >= 60 else v), 0, 100)
    return out, pdec
