import sys, warnings, itertools; warnings.filterwarnings("ignore"); sys.path.insert(0, "recherche")
from modele import *
from scipy.stats import spearmanr
d = sorare(); p, m = fpl(); r = relier(d, p); d, ca, cb = preparer(d, p, r); d.to_pickle("cache/d.pkl")
print("prix FPL", d[(d.comp == "premier-league-gb-eng") & (d.minsPlayed > 0) & (d.date > "2025-08-10")].prix.notna().mean().round(3))
import buts, runpy; runpy.run_path("recherche/buts.py", run_name="__main__")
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
DEV = ["2026-02", "2026-03", "2026-04", "2026-05"]
V0 = jeu(); L = {}
L["actuel"] = note(suite(V0, lambda a, b: actuel(b), DEV)); L["actuel, L5 avec absences"] = note(suite(V0, lambda a, b: actuel(b, "f_l5z", "f_l15"), DEV)); L["projection Sorare"] = note(suite(V0, lambda a, b: b.proj, DEV))
def essaie(nom, V, **k): L[nom] = note(suite(V, lambda a, b: mecanique(a, b, **k).pred, DEV))
essaie("base", V0)
for k in (3, 12, 20): essaie(f"kx={k}", V0, kx=k)
for k in (3, 10, 20): essaie(f"kaa={k}", V0, kaa=k)
for h in (4, 8, 20, 35): essaie(f"mémoire AA={h}", V0, h=h)
essaie("prix", V0, prix=True); essaie("prix kx=12", V0, prix=True, kx=12)
for e in (.6, 1.3): essaie(f"élasticité={e}", V0, elas=e)
for k in (15, 150): essaie(f"kaut={k}", V0, kaut=k)
V1 = jeu(ajuste=True); essaie("AA ajusté du contexte", V1); essaie("AA ajusté mémoire 20", V1, h=20); essaie("AA ajusté mémoire 20 + prix", V1, h=20, prix=True)
for z in (10, 35): essaie(f"mémoire xG={z}", jeu(hl=dict(xg=z, xa=z, aa=12)))
essaie("autres compétitions poids 1", jeu(poids_autre=1)); essaie("autres compétitions poids 0.2", jeu(poids_autre=.2))
print("\nRÉGLAGE (févr.-mai 2026 uniquement)"); print(pd.DataFrame(L).T.round(4).to_string())
