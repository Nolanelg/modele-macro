"""Calcule tout à partir de la copie locale et écrit les fichiers lus par l'application."""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from . import droits, essai, instantane, modele, reactions
from . import parametres as P
from .chemins import SORTIE_APP
from .indicateurs import INDICATEURS

NOMS = {"USD": "Dollar américain", "EUR": "Euro", "GBP": "Livre sterling", "JPY": "Yen", "CHF": "Franc suisse",
        "CAD": "Dollar canadien", "AUD": "Dollar australien", "NZD": "Dollar néo-zélandais"}


def _propre(x):
    if isinstance(x, dict):
        return {str(k): _propre(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_propre(v) for v in x]
    if isinstance(x, np.ndarray):
        return [_propre(v) for v in x.tolist()]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        x = float(x)
        return None if math.isnan(x) or math.isinf(x) else (int(x) if x == int(x) and abs(x) < 1e12 else x)
    return x


def ecrire(nom: str, contenu) -> int:
    SORTIE_APP.mkdir(parents=True, exist_ok=True)
    texte = json.dumps(_propre(contenu), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    corps = f"window.DONNEES=window.DONNEES||{{}};DONNEES.{nom}={texte};\n"
    (SORTIE_APP / f"{nom}.js").write_text(corps, encoding="utf-8")
    return len(corps)


def _colonnes(t: pd.DataFrame, chiffres: int, facteur: float = 1.0) -> dict:
    return {c: np.round(t[c].to_numpy(float) * facteur, chiffres) for c in t.columns}


def _jours(ix: pd.DatetimeIndex) -> list[int]:
    """Nombre de jours depuis 1970 : compact et sans fuseau."""
    return ((ix - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).astype(int).tolist()


def exporter(d: instantane.Donnees | None = None, maintenant: pd.Timestamp | None = None, dire=print) -> dict:
    d = d or instantane.lire()
    # On calcule au moment de la collecte : relancer plus tard sans nouvelles données ne vieillit rien.
    maintenant = maintenant or pd.Timestamp(d.provenance["genere"])
    ev = modele.surprises(d.evenements, jusqua=maintenant)
    jours = modele.calendrier(maintenant)
    s = modele.scorer(ev, jours)
    debut = int(jours.searchsorted(pd.Timestamp("2005-01-03")))
    dire(f"  {len(ev)} annonces, {int(ev['z'].notna().sum())} surprises notées, score jusqu'au {jours[-1].date()}")

    ecrire("reglages", {
        "devises": P.DEVISES, "noms": NOMS, "paires": P.PAIRES, "categories": P.CATEGORIES, "demiVies": P.DEMI_VIES,
        "plafond": P.PLAFOND_Z, "fraisPb": P.FRAIS_PB, "horizon": P.HORIZON, "volCible": P.VOL_CIBLE,
        "debutTest": str(P.DEBUT_TEST.date()), "finDev": str(P.FIN_DEVELOPPEMENT.date()),
        "calculeAu": maintenant.strftime("%Y-%m-%dT%H:%M:%SZ"), "dernierPrix": str(d.changes_h10.dropna().index[-1].date()),
        "indicateurs": [{"code": i.code, "devise": i.devise, "categorie": i.categorie, "nom": i.nom, "unite": i.unite,
                         "mode": i.mode, "frequence": i.frequence, "signe": i.signe, "heure": i.heure, "source": i.source,
                         "lien": i.lien, "decimales": i.decimales} for i in INDICATEURS.values()],
        "sources": [{"nom": x.nom, "usage": x.usage, "livree": x.republiable, "conditions": x.conditions, "lien": x.lien,
                     "mention": x.mention} for x in droits.SOURCES.values()]})

    # --- scores quotidiens
    f = slice(debut, None)
    ecrire("scores", {"jours": _jours(jours[f]), "score": _colonnes(s.score.iloc[f], 0, 100),
                      "amplitude": _colonnes(s.amplitude.iloc[f], 0, 1000)})

    # --- annonces
    codes = {c: i for i, c in enumerate(INDICATEURS)}
    cle = pd.MultiIndex.from_frame(s.evenements[["indicateur", "publie", "periode"]])
    entree = pd.Series(s.evenements["entree"].to_numpy() - debut, cle)
    poids = pd.Series(s.evenements["poids"].to_numpy(), cle)
    ici = pd.MultiIndex.from_frame(ev[["indicateur", "publie", "periode"]])
    q_date, q_val = ["exacte", "calculee", "prudente"], ["premiere", "non_revisee", "actuelle"]
    garde = (ev["publie"] >= "2003").to_numpy()
    e = ev[garde]
    sig = lambda v: [None if math.isnan(x) else float(f"{x:.4g}") for x in v.astype(float)]  # noqa: E731
    ecrire("evenements", {
        "ind": e["indicateur"].map(codes).tolist(), "periode": e["periode"].tolist(),
        "publie": (e["publie"].astype("datetime64[s, UTC]").astype("int64") // 60).tolist(),
        "valeur": sig(e["valeur"]), "precedent": sig(e["precedent"]), "attendu": sig(e["attendu"]),
        "amplitude": sig(e["amplitude"]), "z": np.round(e["z"].to_numpy(float), 3),
        "externe": (e["origine"] == "institution").astype(int).tolist(),
        "qDate": e["q_date"].map(q_date.index).tolist(), "qValeur": e["q_valeur"].map(q_val.index).tolist(),
        "entree": [None if pd.isna(x) else int(x) for x in entree.reindex(ici[garde])],
        "poids": np.round(poids.reindex(ici[garde]).to_numpy(float), 4)})

    # --- réactions, annonce par annonce
    r = reactions.mesurer(ev, d.changes_h10, d.taux_2a)
    rev = r["evenements"]
    k = (rev["publie"] >= "2003").to_numpy()
    rang = pd.Series(np.arange(len(e)), pd.MultiIndex.from_frame(e[["indicateur", "publie", "periode"]]))
    coder = lambda t, m: [None if np.isnan(l[0]) else [None if np.isnan(x) else int(round(x * m)) for x in l] for l in t]  # noqa: E731
    ecrire("reactions", {
        "ev": rang.reindex(pd.MultiIndex.from_frame(rev.loc[k, ["indicateur", "publie", "periode"]])).astype(int).tolist(),
        "panier": coder(r["panier"][k], 100), "dollar": coder(r["dollar"][k], 100), "taux": coder(r["taux"][k], 10)})

    # --- prix
    x = d.changes_h10.dropna().loc["2005":]
    t2 = d.taux_2a.loc["2005":]
    ecrire("prix", {"jours": _jours(x.index), "changes": {c: [float(f"{v:.6g}") for v in x[c]] for c in x},
                    "joursTaux": _jours(t2.index), "taux2a": _colonnes(t2, 0, 1000),
                    "directeurs": {c: [[int(j), float(v)] for j, v in zip(
                        _jours(u.index), u)] for c in P.DEVISES for u in [_marches(d.taux_directeurs[c].loc["2005":])]}})

    # --- test sur le passé
    b = _essai(ev, s, d, dire)
    ecrire("essai", b)
    ecrire("controle", {"bce": reactions.preuve_heure_bce(ev, d.changes_h10, d.changes_bce),
                        "sources": d.provenance, "qualite": _qualite(ev)})
    total = sum(p.stat().st_size for p in SORTIE_APP.glob("*.js"))
    dire(f"  application : {total / 1e6:.1f} Mo")
    return b


def _marches(s: pd.Series) -> pd.Series:
    s = s.dropna()
    return s[s.diff().fillna(1).abs() > 1e-9]


def _qualite(ev: pd.DataFrame) -> dict:
    sortie = {}
    for code, g in ev.groupby("indicateur"):
        n = g[g["z"].notna()]
        sortie[code] = {"n": len(g), "notees": len(n), "debut": str(n["publie"].min().date()) if len(n) else None,
                        "exactes": float((g["q_date"] == "exacte").mean()), "calculees": float((g["q_date"] == "calculee").mean()),
                        "premieres": float((g["q_valeur"] == "premiere").mean()),
                        "nonRevisees": float((g["q_valeur"] == "non_revisee").mean()),
                        "institution": float((n["origine"] == "institution").mean()) if len(n) else 0.0,
                        "derniere": str(g.sort_values("publie")["periode"].iloc[-1]),
                        "dernierePublication": str(g["publie"].max().date())}
    return sortie


def _essai(ev, s, d, dire) -> dict:
    m = essai.preparer(d.changes_h10, d.taux_directeurs)
    macro = essai.signal_macro(s.score, m)
    signaux = {"macro": macro, "portage": essai.signal_portage(m), "tendance": essai.signal_tendance(m),
               "panier": essai.signal_panier(m)}
    res = {k: essai.simuler(v, m) for k, v in signaux.items()}
    j = res["macro"].jours
    zones = essai.couper(j)

    def fiche(r):
        return {z: essai.mesures(r.net[c], j[c], r.echange[c]) for z, c in zones.items()}

    def sharpe(r):
        return {z: essai.mesures(r.net[c], j[c]).get("sharpe") for z, c in zones.items()}
    tirages = essai.hasard(macro, m)
    reel = sharpe(res["macro"])
    ans = pd.Series(j.year)
    annuel = {k: [float(np.prod(1 + r.net[(ans == a).to_numpy()]) - 1) for a in sorted(ans.unique())] for k, r in res.items()}
    par_devise = (res["macro"].poids * (m.change + m.portage)[-len(j):])
    ic = {h: essai.pouvoir_de_classement(macro, m, h) for h in (1, 5, 20)}
    seuls = {}
    for cat, t in s.categories.items():
        seuls[cat] = sharpe(essai.simuler(t.reindex(m.jours)[P.DEVISES].to_numpy(), m))
    net = {k: np.round(1e4 * r.net, 1) for k, r in res.items()}
    dernier = essai.positions(macro, m, np.array([len(m.jours) - 1]))[0]
    dire(f"  Sharpe du modèle : {reel['developpement']:.2f} en développement, {reel['verification']:.2f} en vérification")
    pas = np.flatnonzero(res["macro"].echange > 0)
    return {
        "jours": _jours(j), "net": net, "brutMacro": np.round(1e4 * res["macro"].brut, 1),
        "mesures": {k: fiche(r) for k, r in res.items()},
        "mesuresBrut": {z: essai.mesures(res["macro"].brut[c], j[c]) for z, c in zones.items()},
        "hasard": {z: {"sharpes": np.round(v, 3), "proportion": float((v >= reel[z]).mean())} for z, v in tirages.items()},
        "frais": {str(k): sharpe(essai.simuler(macro, m, frais=k)) for k in (0, 1, 2, 3)},
        "demiVies": {str(k): sharpe(essai.simuler(essai.signal_macro(essai.scores_avec(ev, s.jours, k), m), m)) for k in (0.5, 1, 2)},
        "delais": {str(k): sharpe(essai.simuler(macro, m, delai=k)) for k in (1, 2, 5)},
        "seuls": seuls, "annees": sorted(int(a) for a in ans.unique()), "annuel": annuel,
        "parDevise": {z: {dv: float(par_devise[c, i].sum()) for i, dv in enumerate(P.DEVISES)} for z, c in zones.items()},
        "classement": {str(h): {"moyenne": float(v.mean()), "t": float(v.mean() / v.std() * np.sqrt(len(v))), "n": len(v)} for h, v in ic.items()},
        "correlations": {k: float(np.corrcoef(res["macro"].net, res[k].net)[0, 1]) for k in res if k != "macro"},
        "poids": {"jours": _jours(j[pas]), "valeurs": {dv: np.round(res["macro"].poids[np.minimum(pas + 1, len(j) - 1), i], 3) for i, dv in enumerate(P.DEVISES)}},
        "position": {"jour": str(m.jours[-1].date()), "poids": {dv: float(dernier[i]) for i, dv in enumerate(P.DEVISES)}}}
