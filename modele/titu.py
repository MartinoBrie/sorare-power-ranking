"""Chance d'être titulaire, dans les 4 championnats : habitudes du joueur, fatigue, concurrence au poste et rotation propre à l'entraîneur."""
from .modele import *
from sklearn.ensemble import HistGradientBoostingClassifier
POSN = {q: i for i, q in enumerate(PO)}

def rotations(D):
    """Pour chaque équipe et chaque match : part du onze changée depuis le match d'avant, et habitude de l'entraîneur jusque-là."""
    S = D[D.st == 1].groupby(["eq", "gid"]).agg(date=("date", "first"), coach=("coach", "first"), xi=("slug", frozenset), comp=("comp", "first")).reset_index().sort_values("date"); R = []; H = {}; J = {}
    M = D.groupby(["eq", "gid"]).agg(date=("date", "first"), coach=("coach", "first")).reset_index().sort_values("date"); xi = {(a.eq_, a.gid): a.xi for a in S.rename(columns={"eq": "eq_"}).itertuples()}; der, mand = {}, {}
    for a in M.rename(columns={"eq": "eq_"}).itertuples():
        c = a.coach or "?"; h = H.setdefault(c, [0., 0.]); u = J.setdefault(c, [0., 0.]); p = der.get(a.eq_); rep = min((a.date - p[0]).total_seconds() / 86400, 30) if p else 30.; t = mand.get(a.eq_)
        mand[a.eq_] = [c, t[1] + 1] if t and t[0] == c else [c, 0]; x = xi.get((a.eq_, a.gid)); ch = 1 - len(x & p[1]) / len(x) if x and p and p[1] and len(x) >= 7 and len(p[1]) >= 7 else np.nan
        R.append((a.eq_, a.gid, a.date, c, rep, mand[a.eq_][1], (h[0] + 8 * .3) / (h[1] + 8), (u[0] + 6 * .38) / (u[1] + 6), h[1], ch))
        if ch == ch and p[2] == c:
            h[0], h[1] = h[0] * .985 + ch, h[1] * .985 + 1
            if rep <= 4.6: u[0], u[1] = u[0] * .985 + ch, u[1] * .985 + 1
        if x: der[a.eq_] = (a.date, x, c)
    return pd.DataFrame(R, columns=["eq", "gid", "date", "coach", "rep", "mandat", "rot", "rot_c", "rot_n", "chg"])

SUIVIES = GRANDS + ["uefa-champions-league", "uefa-europa-league", "uefa-europa-conference-league"]
COL = ["europe", "f1", "f4", "f12", "d1", "d2", "hg", "m3", "m1", "champ6", "bancs", "entre", "rep", "repj", "charge", "suiv", "suiv_eu", "prec_eu", "rouge", "mandat", "rot", "rot_c", "fc", "fc_n", "n", "posn", "mvr", "conc", "place", "force", "chance", "aligne", "sorti"]
def tableau(d, futur=False, agenda=None):
    """Une ligne par joueur et par match de championnat de son club, avec ce qu'on savait avant."""
    D = d[d.club & d.prim & (d.comp != "friendlies")].sort_values("date").reset_index(drop=True); D["st"] = (D.gameStarted == 1).astype(int)
    if "coach" not in D: D["coach"] = None
    R = rotations(D); D = D.merge(R.drop(columns=["date", "coach"]), on=["eq", "gid"], how="left"); D["eu"] = D.comp.str.startswith("uefa").astype(float); L = []
    cal = {e: t.drop_duplicates("gid").sort_values("date")[["date", "eu"]].values for e, t in D.groupby("eq")}
    for e, x in (agenda or {}).items():   # matchs déjà programmés
        if e in cal: cal[e] = np.array(sorted({(pd.Timestamp(a), float(b)) for a, b in [*map(tuple, cal[e]), *x]}), dtype=object)
    for s, t in D.groupby("slug", sort=False):
        n = len(t); g, st, m = t.banc.values.astype(bool), t.st.values, t.minsPlayed.values; co, dt, eq, ch, w0 = t.comp.values, t.date.values, t["eq"].values, t.coach.values, np.where(t.comp.isin(GRANDS), 1., .4); red = t.redCard.values; mv = t.b_market_value_eur.values if "b_market_value_eur" in t else np.full(n, np.nan); v = np.nan
        ix = t.index.values; dom = t.comp.isin(GRANDS).values; but = t.comp.isin(SUIVIES).values if not futur else t.gid.astype(str).str.startswith("F|").values
        for i in range(n):
            if i and mv[i - 1] == mv[i - 1]: v = mv[i - 1]
            if not but[i] or i < 2 or (t.date.iat[i] < pd.Timestamp("2025-09-10", tz="UTC")): continue
            a = np.arange(max(0, i - 40), i); I = a[g[a]]; h = lambda k, u=I: ((.5 ** (np.arange(len(u))[::-1] / k) * w0[u] * st[u]).sum() + .4) / ((.5 ** (np.arange(len(u))[::-1] / k) * w0[u]).sum() + 1)
            hg = 0
            for x in g[a][::-1]:
                if x: break
                hg += 1
            c6 = a[dom[a]][-6:]; ld = a[dom[a]][-1:]; me = I[ch[I] == ch[i]]; P = a[m[a] > 0]; dj = (dt[i] - dt[a]) / np.timedelta64(1, "D"); b5 = a[-5:]
            L.append((ix[i], h(1.2), h(4), h(12), st[i - 1], st[i - 2], min(hg, 10), m[a[-3:]].mean(), m[i - 1], st[c6].mean() if len(c6) else np.nan, (g[b5] & (m[b5] == 0)).mean(), ((m[b5] > 0) & (st[b5] == 0)).mean(), (dt[i] - dt[P[-1]]) / np.timedelta64(1, "D") if len(P) else 99., m[a][dj <= 9].sum(), float(len(ld) and red[ld[0]] > 0), h(6, me) if len(me) else np.nan, len(me), len(I), v, float(eq[i - 1] == eq[i]), float(st[i - 1] and m[i - 1] < 60)))
    F = pd.DataFrame(L, columns=["ix", "f1", "f4", "f12", "d1", "d2", "hg", "m3", "m1", "champ6", "bancs", "entre", "repj", "charge", "rouge", "fc", "fc_n", "n", "mv", "aligne", "sorti"]).set_index("ix"); F["repj"] = F.repj.clip(upper=60)
    X = D[["slug", "gid", "date", "eq", "adv", "comp", "pos", "st", "coach", "rep", "mandat", "rot", "rot_c", "chg", "lf", "la", "banc"]].join(F, how="inner"); X["posn"] = X.pos.map(POSN); X["europe"] = (~X.comp.isin(GRANDS)).astype(float); X["force"] = X.lf - X.la; sv, se, pe = [], [], []
    for e, dd in zip(X["eq"], X.date):
        c = cal[e]; z = [(u - dd).total_seconds() / 86400 for u in c[:, 0]]; ap = [(q, w) for q, w in zip(z, c[:, 1]) if q > .3]; av = [(q, w) for q, w in zip(z, c[:, 1]) if q < -.3]
        sv.append(min(ap[0][0], 15) if ap else np.nan); se.append(ap[0][1] if ap and ap[0][0] < 5 else 0.); pe.append(av[-1][1] if av and av[-1][0] > -5 else 0.)
    X["suiv"], X["suiv_eu"], X["prec_eu"] = sv, se, pe
    if futur: X["rep"] = [min([-q for q in ((u - dd).total_seconds() / 86400 for u in cal[e][:, 0]) if q < -.3], default=30.) for e, dd in zip(X["eq"], X.date)]; X["rep"] = X.rep.clip(upper=30)
    k = X.groupby(["gid", "eq", "pos"]); X["dispo_"] = X.f4 * (X.hg < 2); X["conc"] = k.dispo_.transform("sum") - X.dispo_; X["mvr"] = k.mv.rank(ascending=False, pct=True)
    tp = D[D.comp.isin(SUIVIES)].groupby(["eq", "gid", "pos"]).agg(q=("st", "sum"), date=("date", "first")).reset_index().sort_values("date"); tp["place"] = tp.groupby(["eq", "pos"]).q.transform(lambda s: s.shift().rolling(8, min_periods=1).mean()); X = X.merge(tp[["eq", "gid", "pos", "place"]], on=["eq", "gid", "pos"], how="left"); X["chance"] = np.nan
    return X

def apprend(X, graines=4):
    c = [k for k in COL if X[k].nunique() > 1]   # une colonne constante n'apprend rien
    return c, [HistGradientBoostingClassifier(max_iter=260, learning_rate=.035, max_leaf_nodes=12, min_samples_leaf=80, l2_regularization=20, max_features=.4, random_state=s).fit(X[c].astype(float), X.st) for s in range(graines)]
def proba(M, X): return np.mean([m.predict_proba(X[M[0]].astype(float))[:, 1] for m in M[1]], 0)

def equilibre(X, p, force=1.):
    """Une équipe aligne onze joueurs, dont un seul gardien : on ajuste les chances d'une même équipe pour que le total soit juste."""
    l = np.log(np.clip(p, .002, .998) / (1 - np.clip(p, .002, .998))); out = p.copy(); gk = (X.pos == "Goalkeeper").values
    for _, ix in X.reset_index(drop=True).groupby(["gid", "eq"]).indices.items():
        for u, but in ((ix[gk[ix]], 1.), (ix[~gk[ix]], 10.)):
            if not len(u): continue
            b = min(but, len(u) - .5) if len(u) > 1 else None
            if b is None or p[u].sum() < .55 * but: continue
            lo, hi = -4., 4.
            for _ in range(30):
                z = (lo + hi) / 2; lo, hi = (z, hi) if (1 / (1 + np.exp(-l[u] - z))).sum() < b else (lo, z)
            out[u] = 1 / (1 + np.exp(-l[u] - force * z))
    return out

def previsions(d, clubs, effectif, chance, coachs, n=3, jours=24):
    """{(joueur, équipe, date): chance} pour les prochains matchs. effectif : {joueur: équipe}, chance(joueur, date) : 0 à 100 ou vide."""
    X = tableau(d); X["chance"] = [chance.passe(s, t, c) for s, t, c in zip(X.slug, X.date, X.comp)]; M = apprend(X); print("  titularisations : %d exemples" % len(X))
    D = d[d.club & d.prim & (d.comp != "friendlies")]; der = D.sort_values("date").groupby("slug").tail(1).set_index("slug", drop=False); fin = pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=jours); S = {}
    G = {c["s"]: [g for g in c["games"] if g["cp"] in SUIVIES and pd.Timestamp(g["date"]) < fin][:n] for c in clubs}; agenda = {c["s"]: [(g["date"], float(g["cp"].startswith("uefa"))) for g in c["games"]] for c in clubs}
    dc = D.sort_values("date").dropna(subset=["coach"]).groupby("eq").coach.last().to_dict() if "coach" in D else {}
    for k in range(n):
        F = []
        for s, e in effectif.items():
            if s not in der.index or len(G.get(e, [])) <= k: continue
            g = G[e][k]; z = der.loc[s].copy(); z["date"], z["gid"], z["eq"], z["adv"], z["comp"], z["dom"] = pd.Timestamp(g["date"]), "F|%s|%d" % (e, k), e, g["os"], g["cp"], int(g["home"]); z["lf"], z["la"] = g.get("x") or (MOY, MOY); z["gameStarted"], z["minsPlayed"], z["banc"], z["redCard"], z["coach"] = 0, 0, True, 0, coachs.get(e) or dc.get(e); F.append(z)
        if not F: continue
        F = pd.DataFrame(F); Y = tableau(pd.concat([D[D.slug.isin(F.slug) | D["eq"].isin(F["eq"])], F.astype({c: D[c].dtype for c in ("gameStarted", "minsPlayed", "redCard", "dom") if c in D})], ignore_index=True), True, agenda); Y["chance"] = [chance(s, t) for s, t in zip(Y.slug, Y.date)]; p = proba(M, Y); p = np.where(Y.chance == 0, np.minimum(p, .01), p)
        q = equilibre(Y, p); q = np.where(Y.chance == 0, np.minimum(q, .01), q); S.update({(s, e, t.strftime("%Y-%m-%dT%H:%M")): float(v) for s, e, t, v in zip(Y.slug, Y["eq"], Y.date, q)})
        if k == 0: print("  prochain match : %d joueurs, %d équipes, total moyen %.1f titulaires" % (len(Y), Y["eq"].nunique(), q.sum() / Y["eq"].nunique()))
    return S


def niveau(S, lignes, force=.06, borne=15.):
    """Les meilleurs d'une équipe à leur poste débutent un peu plus souvent que leurs habitudes ne le disent, les moins bons un peu moins.
    S : {(joueur, équipe, jour): chance}. lignes : [(joueur, équipe, jour, poste, score projeté)]. Vérifié sur les dix mois de 2026 : mieux neuf mois sur dix."""
    m = {}
    for s, e, j, po, v in lignes: m.setdefault((e, j, po), []).append(v)
    R = dict(S); n = 0
    for s, e, j, po, v in lignes:
        p, z = S.get((s, e, j)), m[(e, j, po)]
        if p is None or p <= .011 or len(z) < 2: continue
        R[(s, e, j)] = float(1 / (1 + np.exp(-np.log(np.clip(p, .004, .996) / (1 - np.clip(p, .004, .996))) - force * np.clip(v - sum(z) / len(z), -borne, borne)))); n += 1
    return R, n
