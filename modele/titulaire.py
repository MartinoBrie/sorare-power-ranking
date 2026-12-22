"""Chance d'être titulaire en Premier League : habitudes récentes du joueur x disponibilité annoncée par la FPL."""
from .base import *
from scipy.optimize import minimize
NOMS = ["court", "long", "dernier", "hors_groupe", "minutes", "forfait", "doute"]

def etat(t):
    """Résumé de ce qu'on sait avant le prochain match, à partir des matchs de club passés (du plus ancien au plus récent)."""
    L = t[t.club & (t.comp != "friendlies")].tail(40)
    if L.empty: return None
    w = np.where(L.comp.isin(["premier-league-gb-eng", "laliga-es", "bundesliga-de", "ligue-1-fr"]), 1.0, .35); g, s, m = L.banc.values, (L.gameStarted == 1).values, L.minsPlayed.values
    I = np.where(g)[0]; age = np.arange(len(I))[::-1]
    f = lambda h: ((.5 ** (age / h) * w[I] * s[I]).sum() + .4) / ((.5 ** (age / h) * w[I]).sum() + 1)
    k = 0
    for x in g[::-1]:
        if x: break
        k += 1
    q = np.arange(len(L))[-3:]
    return [f(2), f(10), float(s[-1]), min(k, 6) / 6, m[q].mean() / 90]

def variables_t(E, chance):
    c = np.asarray(chance, float) / 100; return np.column_stack([np.ones(len(c)), np.asarray(E, float), (c < .01), np.where(c < .01, 0, 1 - c)])

def apprendre(X, y, l2=2.0):
    def f(b):
        z = np.clip(X @ b, -30, 30); p = 1 / (1 + np.exp(-z)); return -(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12)).sum() + l2 * (b[1:] ** 2).sum(), X.T @ (p - y) + 2 * l2 * np.r_[0, b[1:]]
    return minimize(f, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B").x

def predire(X, b): return 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))

def exemples(d, r, M):
    """Un exemple par joueur relié et par match de Premier League de son club."""
    c = chances().set_index(["player_code", "saison", "gw"]).chance; code = r.set_index("slug").player_code; gw = M.groupby("jour").agg(gw=("gw", lambda x: x.mode()[0]), saison=("saison", "first"))
    L = []
    for sl, t in d[d.prim & d.slug.isin(code.index)].groupby("slug", sort=False):
        t = t.sort_values("date").reset_index(drop=True)
        for i in np.where((t.comp == "premier-league-gb-eng") & (t.date > "2025-09-10"))[0]:
            j = t.date[i].date(); 
            if j not in gw.index: continue
            e = etat(t.iloc[max(0, i - 60):i])
            if e is None: continue
            k = c.get((code[sl], gw.saison[j], gw.gw[j]))
            if k is None or not np.isfinite(k): continue
            p = t.iloc[max(0, i - 10):i]; L.append([sl, t.date[i], float(t.gameStarted[i] == 1), k, (p.gameStarted == 1).mean(), *e])
    return pd.DataFrame(L, columns=["slug", "date", "y", "chance", "dix", *NOMS[:5]])
