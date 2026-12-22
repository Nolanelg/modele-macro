"""Réaction des marchés autour des annonces, du jour même (J0) à J+20.

Pour chaque annonce dont l'heure est sûre, on part du dernier relevé pris avant elle.
J0 est le premier relevé pris après. On mesure la devise contre le panier des sept
autres, contre dollar, et le taux d'État à 2 ans du pays.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import modele
from . import parametres as P
from .indicateurs import INDICATEURS
from .sources.prix import HEURES_RELEVE


def trajectoires(publie, serie: pd.Series, heure: tuple[str, str], horizon: int = P.HORIZON) -> np.ndarray:
    """Écart au dernier relevé d'avant l'annonce, pour J0..J+horizon. NaN si pas encore connu."""
    s = serie.dropna()
    releves = modele.instants(s.index, *heure)
    v = s.to_numpy(float)
    j0 = modele.premier_releve_apres(publie, releves)
    sortie = np.full((len(j0), horizon + 1), np.nan)
    p = pd.DatetimeIndex(publie)
    for i, j in enumerate(j0):
        # un trou de plus d'une semaine autour de l'annonce rend la mesure sans objet
        if j == 0 or j >= len(v) or (releves[j] - p[i]).days > 6 or (p[i] - releves[j - 1]).days > 6:
            continue
        fin = min(j + horizon + 1, len(v))
        sortie[i, :fin - j] = v[j:fin] - v[j - 1]
    return sortie


def contre_panier(changes: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Log-prix x 100 (donc en %), contre dollar et contre la moyenne des sept autres devises."""
    x = np.log(changes.dropna(how="any"))
    x["USD"] = 0.0
    x = 100 * x[P.DEVISES]
    n = len(P.DEVISES)
    autres = (x.sum(axis=1).to_numpy()[:, None] - x.to_numpy()) / (n - 1)
    return x, x - autres


def mesurer(ev: pd.DataFrame, changes: pd.DataFrame, taux2: pd.DataFrame, sures: bool = True) -> dict:
    """Une ligne par annonce notée : trajectoires en % (changes) et en points de base (taux)."""
    e = ev.dropna(subset=["z"])
    if sures:
        e = e[e["q_date"].isin(["exacte", "calculee"])]
    e = e.reset_index(drop=True)
    dollar, panier = contre_panier(changes)
    f = np.full((len(e), P.HORIZON + 1), np.nan)
    sortie = {"evenements": e, "panier": f.copy(), "dollar": f.copy(), "taux": f.copy()}
    for dev in P.DEVISES:
        ici = np.flatnonzero(e["devise"].to_numpy() == dev)
        if not len(ici):
            continue
        quand = e["publie"].iloc[ici]
        sortie["panier"][ici] = trajectoires(quand, panier[dev], HEURES_RELEVE["fx_h10"])
        if dev != "USD":
            sortie["dollar"][ici] = trajectoires(quand, dollar[dev], HEURES_RELEVE["fx_h10"])
        if dev in taux2:
            sortie["taux"][ici] = 100 * trajectoires(quand, taux2[dev], HEURES_RELEVE[f"2a_{dev}"])
    return sortie


def pente(z: np.ndarray, r: np.ndarray, grappe: np.ndarray | None = None) -> dict:
    """Réaction pour une surprise de 1 : pente de r sur z.

    L'erreur est calculée par grappes (le mois de publication) : les annonces d'un même mois
    vivent les mêmes marchés et ne comptent pas comme des preuves indépendantes.
    """
    ok = ~np.isnan(r) & ~np.isnan(z)
    grappe = np.arange(len(z))[ok] if grappe is None else np.asarray(grappe)[ok]
    z, r = z[ok], r[ok]
    n = len(z)
    if n < 10 or z.std() == 0:
        return {"n": n, "pente": np.nan, "erreur": np.nan, "t": np.nan}
    x = z - z.mean()
    b = (x * r).sum() / (x ** 2).sum()
    u = x * (r - r.mean() - b * x)
    _, rang = np.unique(grappe, return_inverse=True)
    sommes = np.bincount(rang, weights=u)
    g = len(sommes)
    err = np.sqrt((sommes ** 2).sum()) / (x ** 2).sum() * np.sqrt(g / (g - 1) * (n - 1) / (n - 2))
    return {"n": n, "pente": float(b), "erreur": float(err), "t": float(b / err) if err > 0 else np.nan}


def comparables(z: np.ndarray, cible: float) -> np.ndarray:
    """Cas de même sens et d'ampleur proche : entre 0,5 et 1,5 fois la surprise choisie.

    Même règle que dans l'application (application/js/simulateur.js).
    """
    a = abs(cible)
    bas, haut = (0.0, 0.25) if a < 0.25 else (0.5 * a, 1.5 * a if a < 2 else np.inf)
    if a < 0.25:
        return np.abs(z) <= haut
    return (np.sign(z) == np.sign(cible)) & (np.abs(z) >= bas) & (np.abs(z) <= haut)


def preuve_heure_bce(ev: pd.DataFrame, h10: pd.DataFrame, bce: pd.DataFrame) -> dict:
    """Réaction du dollar aux chiffres américains de 8 h 30, le même jour et le lendemain.

    Le fixing de la BCE tombe à 8 h 15 à New York : daté du même jour, il ne peut rien
    contenir. On écarte les quelques semaines par an où le changement d'heure n'a eu lieu que
    d'un côté de l'Atlantique (8 h 30 y tombe avant le fixing).
    """
    e = ev[(ev["indicateur"].isin(["USD.nfp", "USD.cpi"])) & ev["q_date"].isin(["exacte", "calculee"])].dropna(subset=["z"])
    e = e[e["publie"] >= "2005"]
    jour = pd.DatetimeIndex(e["publie"].dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize())
    normal = modele.instants(jour, *HEURES_RELEVE["fx_bce"]) < pd.DatetimeIndex(e["publie"])
    e, jour = e[normal], jour[normal]
    commun = h10.dropna().index.intersection(bce.dropna().index)
    sortie = {"ecartees": int((~normal).sum())}
    for nom, prix in (("h10", h10), ("bce", bce)):
        _, panier = contre_panier(prix.loc[commun])
        r = panier["USD"].diff()
        sortie[nom] = [pente(e["z"].to_numpy(), r.shift(-k).reindex(jour).to_numpy()) for k in (0, 1)]
    return sortie


def nom_indicateur(code: str) -> str:
    return INDICATEURS[code].nom
