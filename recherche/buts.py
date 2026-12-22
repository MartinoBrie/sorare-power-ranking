"""Quelle est la meilleure estimation des buts attendus ? Trois candidats, jugés sur les buts et les xG réels."""
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "recherche")
from modele import *
dev = lambda y, mu: (2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu))).mean()
def cotes_fd():
    L = []
    for f in ("e0_2526.csv", "e0_2627.csv"):
        x = pd.read_csv("cache/" + f, encoding="utf-8-sig"); x["jour"] = pd.to_datetime(x.Date, dayfirst=True).dt.date; L.append(x)
    return pd.concat(L, ignore_index=True)
def depuis_fd(h, n, a, o, u):
    q = 1 / np.array([h, n, a]); q /= q.sum(); po = (1 / o) / (1 / o + 1 / u)
    def f(x):
        l, m = np.exp(x); M = np.outer(poisson.pmf(K, l), poisson.pmf(K, m)); T = np.add.outer(K, K)
        return (np.tril(M, -1).sum() - q[0]) ** 2 + (np.trace(M) - q[1]) ** 2 + (np.triu(M, 1).sum() - q[2]) ** 2 + (M[T > 2.5].sum() - po) ** 2
    return np.exp(minimize(f, [.3, .2], method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-9}).x)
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
if __name__ == "__main__":
    d = pd.read_pickle("cache/d.pkl"); p, M = fpl(); M = M.sort_values("jour").reset_index(drop=True)
    M[["gh", "gaw"]] = M[["home_score", "away_score"]].astype(float); M["xh"], M["xa"] = M.home_expected_goals_xg.fillna(M.gh), M.away_expected_goals_xg.fillna(M.gaw)
    M["mh"], M["ma"] = .65 * M.xh + .35 * M.gh, .65 * M.xa + .35 * M.gaw
    s = d[(d.comp == "premier-league-gb-eng") & (d.dom == 1) & d.lf.notna()].drop_duplicates("gid")[["jour", "gf", "ga", "lf", "la", "eq", "adv"]]
    F = cotes_fd()
    # relie par jour + score + proximité du nom
    import difflib
    def cle(j, H, A, T, a, b):
        c = T[T.jour == j]; 
        if c.empty: return None
        r = [difflib.SequenceMatcher(None, str(H).lower(), str(x).lower()).ratio() + difflib.SequenceMatcher(None, str(A).lower(), str(y).lower()).ratio() for x, y in zip(c[a], c[b])]
        return c.index[int(np.argmax(r))] if max(r) > .7 else None
    s["im"] = [cle(j, H, A, M, "hn", "an") for j, H, A in zip(s.jour, s["eq"], s.adv)]; s["if"] = [cle(j, H, A, F, "HomeTeam", "AwayTeam") for j, H, A in zip(s.jour, s["eq"], s.adv)]
    s = s.dropna(subset=["im", "if"]).drop_duplicates("im")
    s = s[(M.loc[s.im, "gh"].values == s.gf.values) & (M.loc[s.im, "gaw"].values == s.ga.values) & (F.loc[s["if"], "FTHG"].values == s.gf.values)].copy()
    print("matchs communs", len(s))
    y, xg = np.r_[s.gf, s.ga].astype(float), np.r_[M.loc[s.im, "xh"], M.loc[s.im, "xa"]]
    R = {"Sorare (1N2 + clean sheet)": np.r_[s.lf, s.la]}
    for n, c in (("Marché moyen, avant-match (1N2 + plus/moins 2,5)", ["AvgH", "AvgD", "AvgA", "Avg>2.5", "Avg<2.5"]), ("Marché moyen, clôture", ["AvgCH", "AvgCD", "AvgCA", "AvgC>2.5", "AvgC<2.5"])):
        v = np.array([depuis_fd(*F.loc[i, c].astype(float)) for i in s["if"]]); R[n] = np.r_[v[:, 0], v[:, 1]]
    M["lh"], M["la_"] = np.nan, np.nan; q = s.set_index("im"); M.loc[q.index, "lh"], M.loc[q.index, "la_"] = q.lf, q.la
    M["ch"], M["ca"] = M.lh.fillna(M.mh), M.la_.fillna(M.ma)
    jours = sorted(set(s.jour)); test = s[s.jour >= pd.Timestamp("2026-02-01").date()]; msk = np.r_[s.jour >= pd.Timestamp("2026-02-01").date(), s.jour >= pd.Timestamp("2026-02-01").date()]
    for nom, cib in (("Forces buts", ("gh", "gaw")), ("Forces xG", ("xh", "xa")), ("Forces 65% xG", ("mh", "ma")), ("Forces apprises des cotes", ("ch", "ca"))):
        for hl in (45, 90, 180):
            for k in (1, 3):
                E = {j: forces(M, j, hl, k, cib) for j in sorted(set(test.jour))}; v = np.full((len(s), 2), np.nan)
                for i, (j, im) in enumerate(zip(s.jour, s.im)):
                    if j in E: v[i] = E[j](M.hn[im], M.an[im])
                R[f"{nom} hl={hl} k={k}"] = np.r_[v[:, 0], v[:, 1]]
    T = pd.DataFrame({n: {"déviance buts": dev(y[msk], v[msk]), "corr buts": np.corrcoef(y[msk], v[msk])[0, 1], "corr xG": np.corrcoef(xg[msk], v[msk])[0, 1], "erreur xG": np.abs(xg[msk] - v[msk]).mean(), "biais": v[msk].mean() - y[msk].mean()} for n, v in R.items()}).T
    print(T.round(3).sort_values("déviance buts").to_string()); print("matchs jugés", int(msk.sum() / 2))
