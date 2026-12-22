"""Cœur du modèle : prévision, surprise, atténuation, score.

Règle unique de causalité : le calcul d'une annonce n'utilise que les annonces publiées
strictement avant elle ; le score d'un jour n'utilise que celles publiées strictement avant
midi à New York ce jour-là. tests/test_causalite.py le vérifie en détruisant le futur.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import parametres as P
from .indicateurs import INDICATEURS


# --- Prévision avec le passé seulement ---------------------------------------------
def _borner(y: np.ndarray, k: float = 5.0) -> np.ndarray:
    """Ramène les valeurs aberrantes (confinements de 2020) à une distance raisonnable."""
    med = np.median(y)
    mad = 1.4826 * np.median(np.abs(y - med))
    return y if mad == 0 else np.clip(y, med - k * mad, med + k * mad)


def _ridge(X: np.ndarray, y: np.ndarray, x: np.ndarray, crete: float) -> float:
    """Régression à coefficients freinés, constante libre ; variables réduites sur le passé."""
    m, e = X.mean(0), X.std(0)
    e = np.where(e < 1e-9, 1.0, e)
    Z, ym = (X - m) / e, y.mean()
    b = np.linalg.solve(Z.T @ Z + crete * np.eye(X.shape[1]), Z.T @ (y - ym))
    return float(ym + ((x - m) / e) @ b)


def _autoregression(passe: np.ndarray, minimum: int) -> float:
    n = P.RETARDS_PREVISION
    if len(passe) < minimum:
        return np.nan
    v = _borner(passe)
    X = np.column_stack([v[n - 1 - i:len(v) - 1 - i] for i in range(n)])
    return _ridge(X, v[n:], v[-1:-n - 1:-1], P.CRETE)


def _mois_attendu(mois: np.ndarray, saison: int) -> float:
    """Variation habituelle à cette saison, corrigée de la moitié de l'accélération récente."""
    if len(mois) < 3 * saison:
        return np.nan
    memes = mois[-saison::-saison][:5]
    fond = np.nanmean(mois[-5 * saison:])
    return float(np.nanmean(memes) + 0.5 * (np.nanmean(mois[-saison:]) - fond))


def prevoir(d: pd.DataFrame, mode: str, freq: str) -> np.ndarray:
    """Valeur attendue de chaque annonce d'un indicateur, rangées par date de publication."""
    t = d["publie"].to_numpy()
    valeur, precedent = d["valeur"].to_numpy(float), d["precedent"].to_numpy(float)
    mois, sortant = d["mois"].to_numpy(float), d["sortant"].to_numpy(float)
    minimum, sortie = P.OBS_MIN_PREVISION[freq], np.full(len(d), np.nan)
    ecarts = valeur - precedent
    for i in range(len(d)):
        k = int(np.searchsorted(t, t[i], side="left"))  # annonces strictement antérieures
        if mode == "niveau":
            passe = valeur[:k]
            sortie[i] = _autoregression(passe[~np.isnan(passe)], minimum)
        elif mode == "variation":
            passe = ecarts[:k]
            sortie[i] = precedent[i] + _autoregression(passe[~np.isnan(passe)], minimum)
        elif mode == "glissement":
            m = mois[:k]
            attendu = _mois_attendu(m[~np.isnan(m)], 12 if freq == "M" else 4) if k == i else np.nan
            if np.isnan(attendu) or np.isnan(sortant[i]):
                passe = ecarts[:k]
                sortie[i] = precedent[i] + _autoregression(passe[~np.isnan(passe)], minimum)
            else:
                sortie[i] = precedent[i] + attendu - sortant[i]
        elif mode == "taux":
            if k < minimum:
                continue
            avant = np.r_[0.0, valeur[:-1]]       # décision précédente
            if not np.isnan(sortant[i]):
                bon = ~np.isnan(sortant[:k])
                if bon.sum() >= minimum:
                    X = np.column_stack([sortant[:k][bon], avant[:k][bon]])
                    sortie[i] = _ridge(X, valeur[:k][bon], np.array([sortant[i], avant[i]]), P.CRETE)
                    continue
            sortie[i] = _ridge(avant[:k, None], valeur[:k], avant[i:i + 1], P.CRETE)
    return sortie


def _amplitude(passees: np.ndarray, mode: str) -> float:
    """Taille habituelle des surprises passées, sans se laisser dominer par quelques chocs."""
    if mode != "taux":
        seuil = 4 * 1.4826 * np.median(np.abs(passees))
        if seuil > 0:
            passees = np.clip(passees, -seuil, seuil)
    return float(np.sqrt(np.mean(passees ** 2)))


def surprises(evenements: pd.DataFrame, jusqua: pd.Timestamp | None = None) -> pd.DataFrame:
    """Ajoute à chaque annonce : attendu, origine de la prévision, surprise et z."""
    lots = []
    for code, d in evenements.groupby("indicateur", sort=False):
        ind = INDICATEURS[code]
        d = d.sort_values(["publie", "periode"], kind="stable").reset_index(drop=True)
        if jusqua is not None:
            d = d[d["publie"] <= jusqua]
        if d.empty:
            continue
        modele = prevoir(d, ind.mode, ind.frequence)
        externe = d["attendu"].to_numpy(float)
        a_externe = ~np.isnan(externe)
        d["origine"] = np.where(a_externe, "institution", "modele")
        d["attendu"] = np.where(a_externe, externe, modele)
        d["surprise"] = d["valeur"] - d["attendu"]
        s, t = d["surprise"].to_numpy(), d["publie"].to_numpy()
        ampl, z = np.full(len(d), np.nan), np.full(len(d), np.nan)
        minimum = P.HISTORIQUE_MIN[ind.frequence]
        for i in range(len(d)):
            passe = t < t[i]
            memes = passe & (a_externe == a_externe[i]) & ~np.isnan(s)
            tous = passe & ~np.isnan(s)
            if memes.sum() >= minimum:
                ampl[i] = _amplitude(s[memes], ind.mode)
            elif tous.sum() >= minimum:
                ampl[i] = _amplitude(s[tous], ind.mode)
            if ampl[i] > 1e-9 and not np.isnan(s[i]):
                z[i] = np.clip(ind.signe * s[i] / ampl[i], -P.PLAFOND_Z, P.PLAFOND_Z)
        d["amplitude"], d["z"] = ampl, z
        d["devise"], d["categorie"] = ind.devise, ind.categorie
        lots.append(d)
    return pd.concat(lots, ignore_index=True).sort_values(["publie", "indicateur"], kind="stable").reset_index(drop=True)


# --- Alignement des heures ---------------------------------------------------------
def instants(jours: pd.DatetimeIndex, heure: str, fuseau: str) -> pd.DatetimeIndex:
    """Heure exacte, en UTC, d'un relevé quotidien fait à heure locale fixe."""
    h, m = map(int, heure.split(":"))
    return (jours + pd.Timedelta(hours=h, minutes=m)).tz_localize(fuseau).tz_convert("UTC")


def premier_releve_apres(publie, releves: pd.DatetimeIndex) -> np.ndarray:
    """Rang du premier relevé strictement postérieur à chaque annonce (len = pas encore)."""
    p = pd.DatetimeIndex(publie).as_unit("ns").asi8
    return np.searchsorted(releves.as_unit("ns").asi8, p, side="right")


# --- Score -------------------------------------------------------------------------
@dataclass
class Scores:
    jours: pd.DatetimeIndex
    score: pd.DataFrame                    # jour x devise, en unités d'amplitude habituelle
    brut: pd.DataFrame
    amplitude: pd.DataFrame
    categories: dict[str, pd.DataFrame]    # contribution brute de chaque type d'annonce
    evenements: pd.DataFrame               # annonces notées, avec leur jour d'entrée et leur poids


def calendrier(fin: pd.Timestamp | None = None, debut="1999-01-04") -> pd.DatetimeIndex:
    """Jours ouvrés dont le relevé de midi à New York est déjà passé."""
    fin = fin if fin is not None else pd.Timestamp.now(tz="UTC")
    jours = pd.bdate_range(debut, fin.tz_convert("America/New_York").tz_localize(None).normalize())
    return jours[instants(jours, "12:00", "America/New_York") <= fin]


def scorer(ev: pd.DataFrame, jours: pd.DatetimeIndex, demi_vies: dict | None = None) -> Scores:
    demi_vies = demi_vies or P.DEMI_VIES
    midi = instants(jours, "12:00", "America/New_York")
    e = ev.dropna(subset=["z"]).copy()
    e["entree"] = premier_releve_apres(e["publie"], midi)
    e = e[e["entree"] < len(jours)]
    e["poids"] = 1.0 / e.groupby(["devise", "categorie", "entree"])["z"].transform("size")
    n, cats = len(jours), {}
    for cat in P.CATEGORIES:
        chocs = np.zeros((n, len(P.DEVISES)))
        s = e[e["categorie"] == cat]
        colonnes = s["devise"].map({d: i for i, d in enumerate(P.DEVISES)}).to_numpy()
        np.add.at(chocs, (s["entree"].to_numpy(), colonnes), (s["z"] * s["poids"] * P.POIDS[cat]).to_numpy())
        garde, etat = 0.5 ** (1.0 / demi_vies[cat]), np.zeros(len(P.DEVISES))
        sortie = np.empty_like(chocs)
        for i in range(n):
            etat = etat * garde + chocs[i]
            sortie[i] = etat
        cats[cat] = pd.DataFrame(sortie, jours, P.DEVISES)
    brut = sum(cats.values())
    # amplitude passée : moyenne quadratique de tous les jours actifs jusqu'à la veille
    actif = (brut != 0).cumsum() > 0
    carre = (brut ** 2).where(actif)
    amplitude = np.sqrt(carre.expanding(min_periods=250).mean().shift(1))
    return Scores(jours, brut / amplitude, brut, amplitude, cats, e.reset_index(drop=True))


def paires(score: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({p: score[p[:3]] - score[p[3:]] for p in P.PAIRES})
