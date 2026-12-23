"""Score projeté : niveau du joueur en club, débarrassé de la chance, puis simulation de tous les scores possibles du match."""
from .modele import *
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import PoissonRegressor
EUROPE = ("uefa-champions-league", "uefa-europa-league", "uefa-europa-conference-league", "uefa-conference-league")
ING = ["touches", "accurate_pass", "accurate_long_balls", "accurate_cross", "won_contest", "duel_won", "duel_lost", "aerial_won", "won_tackle", "total_clearance", "interception", "ball_recovery", "possession_lost", "was_fouled", "fouls", "big_chance_created", "outfielder_block", "accurate_opposition_half_passes", "progressive_ball_carries_count", "saves", "goals_prevented", "rating"]
REG = dict(kb=8, ingr=True, vieux=.5, autre=.7, euro=1.0, hx=20, kx=6, kaa=6, ep=.8, eliss=1.0, kopp=60, hopp=150, gbm=True)

def ridge(X, y, w=None, l=20.):
    """Régression régularisée, constante libre ; renvoie une fonction."""
    X, y = np.asarray(X, float), np.asarray(y, float); w = np.ones(len(y)) if w is None else np.asarray(w, float); W = w.sum()
    m = (w[:, None] * X).sum(0) / W; s = np.sqrt((w[:, None] * (X - m) ** 2).sum(0) / W) + 1e-9; Z = (X - m) / s; my = (w * y).sum() / W
    b = np.linalg.solve((Z * w[:, None]).T @ Z + l * np.eye(X.shape[1]), (Z * w[:, None]).T @ (y - my))
    f = lambda Q: my + (np.asarray(Q, float) - m) / s @ b; f.b = b / s; return f

CTX = ["c_lf", "c_la", "c_dom", "c_gf", "c_ga", "c_cs", "c_dec"]
def contexte(d):
    d = d.copy(); lf, la = d.lf.fillna(MOY), d.la.fillna(MOY)
    d["c_lf"], d["c_la"], d["c_dom"] = lf - MOY, la - MOY, d.dom - .5
    d["c_gf"], d["c_ga"], d["c_cs"] = (d.gf - lf).clip(-3, 4), (d.ga - la).clip(-3, 4), (d.ga == 0) - np.exp(-la)
    d["c_dec"] = np.minimum(d.goals + d.goalAssist, 3)
    return d

def effets(d, fin):
    """Ce que le match (cotes, score réel, action décisive) ajoute à l'all-around, joueur par joueur comparé à lui-même."""
    R = {}
    for q in PO:
        t = d[(d.pos == q) & d.club & (d.gameStarted == 1) & d.lf.notna() & (d.date < fin) & d.gf.notna()]; g = t.groupby("j")
        if len(t) < 300: R[q] = np.zeros(len(CTX)); continue
        X = (t[CTX] - g[CTX].transform("mean")).values.astype(float); y = (t.aa - g.aa.transform("mean")).values.astype(float)
        R[q] = np.linalg.solve(X.T @ X + 30 * np.diag(X.var(0) + 1e-6), X.T @ y)
    return R

def etats(d, eff, autre=.7, euro=1.0, hx=20, ajuste="tout", **_):
    """Pour chaque titularisation : tout ce qu'on savait AVANT le match, en club uniquement."""
    d = contexte(d); d = d[d.club & (d.comp != "friendlies")].sort_values("date").reset_index(drop=True)
    B = np.array([eff[q] for q in d.pos.values]); X = d[CTX].fillna(0).values.astype(float)
    if ajuste == "cotes": X[:, 3:] = 0
    d["aaj"] = d.aa - (B * X).sum(1) * (ajuste != "rien"); d["sj"] = d.aaj
    d["pds"] = np.where(d.comp.isin(GRANDS), 1., np.where(d.comp.isin(EUROPE), euro, autre)); R = []
    ING_ = [c for c in ING if "b_" + c in d]; MB = d[["b_" + c for c in ING_]].values.astype(float) if ING_ else None; mv = np.log(d.b_market_value_eur.where(d.b_market_value_eur > 0)).values if ING_ else None
    for j, t in d.groupby("j", sort=False):
        ix = t.index.values; mn, st, aaj, w0, eq = t.minsPlayed.values, t.gameStarted.values, t.aaj.values, t.pds.values, t.eq.values if False else t["eq"].values
        xg = np.where(t.xg.isna(), t.xgs, t.xg); xa = np.where(t.xa.isna(), t.xas, t.xa); pen, sot, tir = t.penaltyTaken.values, t.ontargetScoringAtt.values, t.totalScoringAtt.values; cx = np.nan_to_num(t.lf.values / MOY, nan=1.); aut, neg, sc, jo, aa = t.autre_pos.values, t.neg_dec.values, t.score.values, t.date.values, t.aa.values
        for i in range(len(t)):
            if st[i] != 1 and i < len(t) - 1: continue
            P = np.where(mn[:i] > 0)[0]
            if not len(P): continue
            S = P[st[P] == 1]; U = P[st[P] != 1]; f = {"i": ix[i]}; h = lambda n, k: .5 ** (np.arange(n)[::-1] / k)
            for n, y in (("xg", xg), ("xa", xa)):
                k = h(len(P), hx) * w0[P]; f[n] = (k * y[P]).sum(); f[n + "_e"] = (k * mn[P] / 90 * cx[P]).sum()
            for m in (6, 20, 45):
                k = h(len(S), m) * w0[S]; f[f"aa{m}"] = (k * aaj[S]).sum(); f[f"aa{m}_e"] = k.sum()
            if ING_:
                Y = MB[ix[S]]; k = (h(len(S), 20) * w0[S])[:, None] * ~np.isnan(Y); e = k.sum(0); Y = (k * np.nan_to_num(Y)).sum(0); f.update({"b_" + c: Y[u] for u, c in enumerate(ING_)}); f.update({"be_" + c: e[u] for u, c in enumerate(ING_)})
                v = mv[ix[P]]; v = v[~np.isnan(v)]; f["mv"] = v[-1] if len(v) else np.nan
            k = h(len(U), 15) * w0[U]; f["sub"], f["sub_e"] = (k * aaj[U]).sum(), k.sum(); f["sub_m"] = (k * mn[U]).sum() / k.sum() if len(U) else 20.
            k = h(len(P), 25) * w0[P]; f["pen"], f["sot"], f["shot"], f["vol_e"] = (k * pen[P]).sum(), (k * sot[P]).sum(), (k * tir[P]).sum(), (k * mn[P] / 90).sum()
            k = h(len(P), 40) * w0[P]; f["aut"], f["neg"], f["aut_e"] = (k * aut[P]).sum(), (k * neg[P]).sum(), (k * mn[P] / 90).sum()
            k = h(len(S), 8); f["min_s"] = ((k * mn[S]).sum() + 3 * 78) / (k.sum() + 3)
            D = np.arange(max(0, i - 10), i); f["part"] = (st[D] == 1).mean(); f["part3"] = (st[D[-3:]] == 1).mean()
            f["n"], f["repos"] = len(S), min((jo[i] - jo[P[-1]]) / np.timedelta64(1, "D"), 60); f["ici"] = (w0[P] * (eq[P] == eq[i])).sum()
            f["l5"], f["l15"] = sc[P[-5:]].mean(), sc[P[-15:]].mean(); f["sd"] = aa[S[-20:]].std() if len(S) > 4 else np.nan
            R.append(f)
    F = pd.DataFrame(R).set_index("i").add_prefix("f_"); return d.join(F, how="inner")

def voisins(V, kopp=60, hopp=150, **_):
    """All-around laissé à ce poste par l'adversaire, et all-around habituel des coéquipiers au même poste (matchs antérieurs seulement)."""
    V = V.sort_values("date").copy(); m = V.groupby("pos").aaj.transform("mean"); V["b0"] = (V.f_aa20 + 6 * m) / (V.f_aa20_e + 6)
    V["res"] = np.where((V.gameStarted == 1) & V.aaj.notna(), (V.aaj - V.b0).clip(-30, 30), np.nan); jour = (V.date - V.date.min()).dt.total_seconds().values / 86400
    for col, cle, val, k in (("f_opp", ["adv", "pos"], V.res, kopp), ("f_env", ["eq", "pos"], V.b0 - m, 15)):
        s = np.zeros(len(V)); val = val.values
        for _, ix in V.groupby(cle, sort=False).indices.items():
            j, v = jour[ix], np.nan_to_num(val[ix]); ok = ~np.isnan(val[ix]); a = e = 0.; i0 = 0; der = j[0]
            for u in np.unique(j):
                z = .5 ** ((u - der) / hopp); a *= z; e *= z; der = u; c = j == u; s[ix[c]] = a / (e + k); a += v[c].sum(); e += ok[c].sum()
        V[col] = s
    return V

ST = np.linspace(-2.2, 2.2, 9); PS = np.exp(-ST ** 2 / 2); PS /= PS.sum()
def simule(att, aut, neg, lf, la, m, c, sd, gardien=False):
    """Espérance du score sur tous les résultats possibles. m : all-around moyen ; c : effets de (buts pour, buts contre, clean sheet, décisif)."""
    n = len(m); E, H = np.zeros(n), np.zeros(n); part = np.clip(att / lf, 0, .85); pcs = np.exp(-la); mdec = np.minimum(att, 3)
    po, pn = 1 - np.exp(-aut), 1 - np.exp(-neg); tot = np.zeros(n)
    for a in range(7):
        pa = poisson.pmf(a, lf) if a < 6 else poisson.sf(5, lf)
        for b in range(6):
            pb = poisson.pmf(b, la) if b < 5 else poisson.sf(4, la); mm = m + c[0] * (a - lf) + c[1] * (b - la) + c[2] * ((b == 0) - pcs)
            for k in range(0, min(a, 4) + 1):
                pk = binom.pmf(k, a, part) if k < 4 else binom.sf(3, a, part); mk = mm + c[3] * (min(k, 3) - mdec)
                for o, qo in ((0, 1 - po), (1, po)):
                    for g, qg in ((0, 1 - pn), (1, pn)):
                        L = NIV[int(np.clip(k + o - g + (gardien and b == 0), -2, 5))]; q = pa * pb * pk * qo * qg; tot += q
                        for z, w in zip(ST, PS):
                            v = mk + z * sd; s = np.clip(L + (np.maximum(v, 0) if L >= 60 else v), 0, 100); E += q * w * s; H += q * w * (s >= 60)
    return E / tot, H / tot
from scipy.stats import binom

VARS = ["comp_", "base", "f_opp", "f_env", "f_part", "f_part3", "f_n", "f_repos", "f_ici", "f_min_s", "f_sub_m", "lf", "la", "c_dom", "lp", "f_l5", "f_l15", "tend", "ea", "posn", "f_sd", "f_neg_t"]
def predit(tr, te, mix=.5, kb=8, ingr=False, val=True, kx=6, kaa=6, ep=.8, eliss=1.0, gbm=True, detail=False, **_):
    S = []; TR = []
    for q in PO:
        a, b = tr[tr.pos == q].copy(), te[te.pos == q].copy()
        if b.empty: continue
        T_ = pd.concat([a, b], keys=["a", "b"])
        # attendu pour un joueur peu vu : selon son statut, son équipe et ce qu'il fait en sortie de banc
        su = (T_.f_sub / T_.f_sub_e.clip(lower=.01)).where(T_.f_sub_e > .5); msu = su.loc["a"].mean(); T_["su"] = ((su - msu) * T_.f_sub_e / (T_.f_sub_e + 3)).fillna(0)
        if 'f_mv' not in T_ or not val: T_['f_mv'] = 0.
        T_['mv'] = (T_.f_mv - T_.loc['a'].f_mv.median()).fillna(0).clip(-3, 3)
        Q = lambda t: np.column_stack([t.mv, t.mv ** 2, t.f_part, t.f_env, t.su, t.f_min_s, t.f_ici.clip(upper=10)])
        A_ = T_.loc["a"]; pr = ridge(Q(A_), A_.aaj, 1 / (1 + A_.f_n / 8)); p0 = pr(Q(T_))
        bs = lambda h, k: (T_[f"f_aa{h}"] + k * p0) / (T_[f"f_aa{h}_e"] + k)
        T_["base"], T_["tend"], T_["long"] = bs(20, kaa), bs(6, kaa) - bs(20, kaa), bs(45, kaa) - bs(20, kaa)
        # buts et passes : taux du joueur (rapproché de la moyenne du poste ou du prix FPL) x buts attendus de l'équipe
        lp = 0
        for n, y in (("xg", "goals"), ("xa", "goalAssist")):
            r, e = T_["f_" + n], T_[f"f_{n}_e"]; ra, ea = r.loc["a"], e.loc["a"]; m0 = ra.sum() / ea.sum(); P_ = np.column_stack([T_.f_part, T_.f_env, T_.su, T_.mv, T_.mv ** 2]); g = ridge(P_[:len(a)], (ra / ea.clip(lower=.5)).values, ea.values, 60.); pri = np.clip(g(P_), .4 * m0, 2.5 * m0)
            pf = T_.prix.notna().values
            if pf[:len(a)].sum() > 500:
                z = (T_.prix.fillna(5.5) - 5.5).values; Zp = np.column_stack([z, z ** 2]); gp = ridge(Zp[:len(a)][pf[:len(a)]], (ra / ea.clip(lower=.5)).values[pf[:len(a)]], ea.values[pf[:len(a)]], 5.); pri = np.where(pf, np.clip(gp(Zp), .2 * m0, 4 * m0 + .02), pri)
            l = (r + kx * pri) / (e + kx) * T_.f_min_s / 90 * (T_.lf / MOY) ** eliss; l = l * a[y].sum() / l.loc["a"].sum(); lp = lp + l; T_["l_" + n] = l
        T_["att"] = lp; o0, n0 = a.f_aut.sum() / a.f_aut_e.sum(), a.neg_dec.mean()
        T_["aut"] = (T_.f_aut + 40 * o0) / (T_.f_aut_e + 40) * T_.f_min_s / 90; ng = (T_.f_neg + 40 * a.f_neg.sum() / a.f_aut_e.sum()) / (T_.f_aut_e + 40); T_["f_neg_t"] = ng; T_["negp"] = ng * n0 / ng.loc["a"].mean()
        T_["lp"] = T_.att + T_.aut; A_, B_ = T_.loc["a"], T_.loc["b"]
        if q != "Goalkeeper":   # chance d'être décisif : le taux du joueur, corrigé par ce que disent les tirs cadrés, les penaltys, la valeur et le match
            for c, v in (("pen", 30), ("sot", 8), ("shot", 8)): m0 = T_.loc["a"]["f_" + c].sum() / T_.loc["a"].f_vol_e.sum(); T_["r_" + c] = (T_["f_" + c] + v * m0) / (T_.f_vol_e + v)
            G = lambda t: np.column_stack([np.log(t.att + t.aut), np.log(t.lf), t.c_la, t.c_dom, t.mv, t.r_pen, t.r_sot, t.r_shot, t.f_part, t.f_opp, t.f_min_s / 90])
            u = G(T_.loc["a"]); mu, s_ = u.mean(0), u.std(0) + 1e-9; gl = PoissonRegressor(alpha=3e-3, max_iter=500).fit((u - mu) / s_, T_.loc["a"].pos_dec.clip(upper=3))
            n_ = gl.predict((G(T_) - mu) / s_) ** mix * T_.lp ** (1 - mix); r_ = n_ / T_.lp; T_["att"], T_["aut"], T_["lp"] = T_.att * r_, T_.aut * r_, n_
        C_ = [c for c in ING if ingr and "f_b_" + c in T_]
        for c in C_:
            y, e = T_["f_b_" + c].fillna(0), T_["f_be_" + c].fillna(0); T_["z_" + c] = (y - e * (y.loc["a"].sum() / max(e.loc["a"].sum(), 1))) / (e + kb)
        A_, B_ = T_.loc["a"], T_.loc["b"]
        X = lambda t: np.column_stack([t["z_" + c] for c in C_] + [t.mv, t.base, t.tend, t.long, t.c_lf, t.c_la, np.exp(-t.la), t.c_dom, t.f_opp, t.f_env, t.f_part, t.base * t.c_lf / 10, t.base * t.c_la / 10])
        I = lambda t: np.column_stack([t.c_gf, t.c_ga, t.c_cs, t.c_dec - np.minimum(t.att, 3)])
        N = X(A_).shape[1]; g = ridge(np.column_stack([X(A_), I(A_)]), A_.aa, None, 25.); c = g.b[N:]; T_["ea"] = g(np.column_stack([X(T_), np.zeros((len(T_), 4))])); rs = A_.aa - g(np.column_stack([X(A_), I(A_)]))
        sd = np.sqrt(ridge(np.column_stack([A_.base, A_.lp]), rs ** 2, None, 50.)(np.column_stack([T_.base, T_.lp])).clip(20)); T_["comp_"], T_["haut"] = simule(T_.att.values, T_.aut.values, T_.negp.values, T_.lf.values, T_.la.values, T_.ea.values, c, sd, q == "Goalkeeper")
        k = ridge(T_.loc["a"][["comp_"]], T_.loc["a"].score, None, 100.); T_["comp_"] = k(T_[["comp_"]])
        T_["pdec"] = np.exp(-T_.la) if q == "Goalkeeper" else 1 - np.exp(-T_.lp); T_["posn"] = PO.index(q); T_["eaa"] = T_.ea; TR.append(T_.loc["a"]); S.append(T_.loc["b"])
    TR, S = pd.concat(TR), pd.concat(S); S["pred"] = S.comp_
    if gbm and len(TR) > 3000:   # second avis : arbres qui prédisent le score directement, sans passer par la simulation
        F_ = VARS[1:] + ["mv", "r_pen", "r_sot", "r_shot", "f_aa6", "f_aa45", "att"]
        for c in F_:
            for t in (TR, S):
                if c not in t: t[c] = np.nan
        F_ = [c for c in F_ if TR[c].nunique() > 1]
        S["dir"] = sum(HistGradientBoostingRegressor(max_iter=220, learning_rate=.03, max_leaf_nodes=8, min_samples_leaf=200, l2_regularization=60, max_features=.35, random_state=s).fit(TR[F_].astype(float), TR.score).predict(S[F_].astype(float)) for s in range(5)) / 5
    return S.loc[te.index]
