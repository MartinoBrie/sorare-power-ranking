import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "recherche")
from modele import *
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
V["aab"] = V.aa12 / V.aa12_e.clip(lower=.5)
for q, t in V[V.lf.notna()].groupby("pos"):
    X = np.column_stack([np.ones(len(t)), t.aab, t.lf - MOY, t.la - MOY, t.dom]); b, *_ = np.linalg.lstsq(X, t.aa, rcond=None); e = t.aa - X @ b
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * e.var()); print(q, "AA ~ 1, base, lf, la, dom", b.round(2), "t", (b / se).round(1), "R2", round(1 - e.var() / t.aa.var(), 3))
    print("   décisif/match", t.pos_dec.mean().round(3), "autres+", t.autre_pos.mean().round(3), "négatifs", t.neg_dec.mean().round(3), "var score", t.score.var().round(0), "sd aa", e.std().round(1), "min", t.minsPlayed.mean().round(0))
# part de la variance du score due au joueur (plafond atteignable)
g = V.groupby("j").score; n = g.size(); k = n[n >= 8].index; t = V[V.j.isin(k)]; w = t.groupby("j").score.var().mean(); mm = t.groupby("j").score.agg(["mean", "size"])
print("variance totale", t.score.var().round(0), "intra-joueur", w.round(0), "entre joueurs vraie", (mm["mean"].var() - (w / mm["size"]).mean()).round(1))
V.to_pickle("cache/V.pkl"); d.to_pickle("cache/d.pkl")
