"""Prédit le score Sorare d'un titulaire à partir de ses composantes."""
from .base import *
from .bzzoiro import relier as bz_relier
from scipy.stats import poisson
from scipy.optimize import minimize
K = np.arange(9)
MOY = 1.39
GRANDS = ["premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr"]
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

def preparer(d, p, r, bz=None):
    d = d.copy(); d["jour"] = d.date.dt.date
    x = p.merge(r[["slug", "player_code"]], on="player_code")[["slug", "jour", "xg", "xa", "touches_opposition_box", "chances_created", "assists", "prix", "pen", "cpa"]].drop_duplicates(["slug", "jour"])
    d = d.merge(x, on=["slug", "jour"], how="left")
    d.loc[d.comp != "premier-league-gb-eng", ["xg", "xa"]] = np.nan
    if bz is not None:   # vrais xG et xA dans les 4 championnats et les coupes d'Europe ; la FPL ne sert plus que de repli
        d = bz_relier(d, bz); d["xg"], d["xa"] = d.xgb.fillna(d.xg), d.xab.fillna(d.xa)
    ok = d.w.notna() & d.cs.notna() & d.csa.notna()
    u = d[ok].drop_duplicates(["gid", "eq"])
    L = {(a.gid, a.eq): lambdas(a.w, a.n, a.l, a.cs, a.csa) for a in u.itertuples()}
    v = [L.get((g, e), (np.nan, np.nan)) for g, e in zip(d["gid"], d["eq"])]
    d["lf"], d["la"] = [a for a, _ in v], [b for _, b in v]
    # xG / xA approchés depuis les statistiques Sorare, pour les matchs sans donnée xG
    j = d.xg.notna() & d.xa.notna() & (d.minsPlayed > 0) & d.prim
    d["npg"] = d.goals
    d["bco"] = d.bigChanceMissed + np.minimum(d.goals, 1)
    A = lambda t: np.column_stack([t.totalScoringAtt, t.ontargetScoringAtt, t.bigChanceMissed, t.penaltyTaken, t.goals])
    B = lambda t: np.column_stack([t.bigChanceCreated, t.setPieceTaken, t.successfulFinalThirdPasses.fillna(0), t.penAreaEntries.fillna(0), t.goalAssist])
    from scipy.optimize import nnls
    ca, cb = nnls(A(d[j]).astype(float), d.xg[j].values)[0], nnls(B(d[j]).astype(float), d.xa[j].values)[0]
    d["xgs"], d["xas"] = A(d) @ ca, B(d) @ cb
    d["pos_dec"] = d.goals + d.goalAssist + d.assistPenaltyWon + d.clearanceOffLine + d.lastManTackle   # penalty provoqué : seulement s'il est marqué
    d["neg_dec"] = d.penaltyConceded + d.ownGoals + d.redCard + d.errorLeadToGoal
    d["autre_pos"] = d.assistPenaltyWon + d.clearanceOffLine + d.lastManTackle
    return d.sort_values("date").reset_index(drop=True), ca, cb

BCTX = {"Goalkeeper": (2.4, 1.0), "Defender": (1.4, -7.7), "Midfielder": (3.6, -.8), "Forward": (2.5, .3)}
def variables(d, hl=dict(xg=20, xa=20, aa=12), poids_autre=.6, ajuste=False):
    """Pour chaque match : ce qu'on savait AVANT le coup d'envoi."""
    F = {}
    for j, t in d.groupby("j", sort=False):
        t = t.sort_values("date"); idx = t.index.values
        mins, start = t.minsPlayed.values, t.gameStarted.values
        ctx = np.nan_to_num(t.lf.values / MOY, nan=1.0); w0 = np.where(np.isin(t.comp.values, GRANDS), 1, np.where(t.comp.values == "friendlies", 0, poids_autre))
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
    lp, ln, aa = map(np.asarray, (lp, ln, aa)); out, haut, pdec = np.zeros(len(lp)), np.zeros(len(lp)), 1 - np.exp(-lp)
    z = np.linspace(-2.6, 2.6, 27); pz = np.exp(-z ** 2 / 2); pz /= pz.sum()
    for a in range(6):
        for b in range(3):
            q = poisson.pmf(a, lp) * poisson.pmf(b, ln); L = NIV[int(np.clip(a - b, -2, 5))]
            for zz, pp in zip(z, pz):
                v = aa + zz * sd
                s = np.clip(L + (np.maximum(v, 0) if L >= 60 else v), 0, 100); out += q * pp * s; haut += q * pp * (s >= 60)
    return out, pdec, haut

PO = ["Goalkeeper", "Defender", "Midfielder", "Forward"]
CFG = dict(kx=6, kaa=10, h=20, prix=True)
def forces(M, t0, hl, k, cible):
    """Forces d'attaque/défense à la date t0 : log(lambda) = c + dom + att - def, avec oubli et rappel vers la moyenne."""
    x = M[M.jour < t0]; eq = sorted(set(M.hn) | set(M.an)); I = {e: i for i, e in enumerate(eq)}; n = len(eq)
    w = .5 ** (np.array([(t0 - j).days for j in x.jour]) / hl); h, a = x.hn.map(I).values, x.an.map(I).values; y = x[list(cible)].values.astype(float)
    def f(z):
        c, dm, at, de = z[0], z[1], z[2:2 + n], z[2 + n:]
        l1, l2 = np.exp(c + dm + at[h] - de[a]), np.exp(c + at[a] - de[h]); g1, g2 = w * (l1 - y[:, 0]), w * (l2 - y[:, 1])
        g = np.zeros_like(z); g[0] = g1.sum() + g2.sum(); g[1] = g1.sum(); np.add.at(g, 2 + h, g1); np.add.at(g, 2 + a, g2); np.add.at(g, 2 + n + a, -g1); np.add.at(g, 2 + n + h, -g2)
        return (w * (l1 - y[:, 0] * np.log(l1) + l2 - y[:, 1] * np.log(l2))).sum() + k * (at @ at + de @ de), g + np.r_[0, 0, 2 * k * at, 2 * k * de]
    z = minimize(f, np.zeros(2 + 2 * n), jac=True, method="L-BFGS-B").x
    return lambda H, A: (np.exp(z[0] + z[1] + z[2 + I[H]] - z[2 + n + I[A]]), np.exp(z[0] + z[2 + I[A]] - z[2 + n + I[H]]))

def gardien(a, b, ba, bb, neg):
    """Gardien : tout dépend du nombre de buts encaissés (clean sheet = niveau 60, chaque but coûte de l'all-around)."""
    D = lambda t, k: np.column_stack([np.ones(len(t)), k == 1, k == 2, k == 3, k >= 4])
    X = lambda t, k, z: np.column_stack([D(t, k), z - 7.5, t.la - MOY]); R = np.diag([1e-6, 1e-6, 1e-6, 1e-6, 1e-6, 20 * 60., 15.])
    k = a.goalsConceded.clip(upper=4).values; A = X(a, k, ba.values).astype(float); c = np.linalg.solve(A.T @ A + R, A.T @ a.aa.values); sd = (a.aa - A @ c).std()
    E, H, G = np.zeros(len(b)), np.zeros(len(b)), np.zeros(len(b)); z = np.linspace(-2.6, 2.6, 27); pz = np.exp(-z ** 2 / 2); pz /= pz.sum()
    for n in range(5):
        pn = poisson.pmf(n, b.la.values) if n < 4 else 1 - poisson.cdf(3, b.la.values); m = X(b, np.full(len(b), n), bb.values).astype(float) @ c; G += pn * m
        for L, pl in ((60 if n == 0 else 35, 1 - neg), (35 if n == 0 else 15, neg)):
            for zz, pp in zip(z, pz):
                v = m + zz * sd; e = np.clip(L + (np.maximum(v, 0) if L >= 60 else v), 0, 100); E += pn * pl * pp * e; H += pn * pl * pp * (e >= 60)
    return E, np.exp(-b.la.values), H, G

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
            b["pred"], b["pdec"], b["haut"], b["eaa"] = gardien(a, b, base(a), base(b), ln[0] if len(ln) else 0); b["ldec"] = b.pdec; out.append(b); continue
        b["pred"], b["pdec"], b["haut"] = esperance(lp, ln, ea, sd); b["eaa"], b["ldec"] = ea, lp; out.append(b)
    return pd.concat(out).loc[te.index]
