"""Test sur le passé, avec frais et exécution retardée d'un jour.

Le même moteur sert au modèle et aux stratégies simples auxquelles on le compare : mêmes
dates, mêmes frais, même volatilité visée. Seul le signal change.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import modele
from . import parametres as P


@dataclass
class Marche:
    """Rendements quotidiens par devise, contre dollar, portage compris."""
    jours: pd.DatetimeIndex
    prix: np.ndarray            # log du prix en dollars, jours x devises
    change: np.ndarray          # rendement de change entre deux relevés
    portage: np.ndarray         # intérêt couru entre deux relevés, au taux connu la veille
    taux: np.ndarray            # taux directeur connu ce jour-là


def preparer(changes: pd.DataFrame, directeurs: pd.DataFrame) -> Marche:
    x = changes[[d for d in P.DEVISES if d != "USD"]].dropna(how="any").copy()
    x["USD"] = 1.0
    x = x[P.DEVISES]
    log = np.log(x.to_numpy())
    r = np.zeros_like(log)
    r[1:] = np.exp(np.diff(log, axis=0)) - 1
    # taux connu : dernière valeur strictement antérieure au jour
    t = directeurs[P.DEVISES].ffill()
    connu = t.shift(1).reindex(x.index.union(t.index)).ffill().reindex(x.index).to_numpy()
    ecart = np.r_[0, np.diff(x.index.values).astype("timedelta64[D]").astype(int)]
    porte = np.zeros_like(log)
    porte[1:] = np.nan_to_num(connu[:-1]) / 100 * ecart[1:, None] / 365
    return Marche(x.index, log, r, porte, connu)


def positions(signal: np.ndarray, m: Marche, decisions: np.ndarray, vol: bool = True) -> np.ndarray:
    """Poids décidés à chaque date de décision, d'après les prix connus à cet instant."""
    s = signal[decisions]
    w = s - np.nanmean(s, axis=1, keepdims=True)
    w = np.where(np.isnan(w), 0.0, w)
    brut = np.abs(w).sum(1, keepdims=True)
    w = np.divide(w, brut, out=np.zeros_like(w), where=brut > 1e-12)
    if vol:
        for k, d in enumerate(decisions):
            if d < P.FENETRE_VOL:
                w[k] = 0
                continue
            passe = m.change[d - P.FENETRE_VOL + 1:d + 1] @ w[k]
            v = passe.std() * np.sqrt(P.JOURS_AN)
            w[k] *= min(P.VOL_CIBLE / v, P.LEVIER_MAX) if v > 1e-6 else 0.0
    return w


@dataclass
class Resultat:
    jours: pd.DatetimeIndex
    net: np.ndarray
    brut: np.ndarray
    frais: np.ndarray
    portage: np.ndarray
    poids: np.ndarray           # poids détenus pendant chaque journée
    echange: np.ndarray         # montant échangé à chaque date


FRAIS = np.array([P.FRAIS_PB[d] for d in P.DEVISES]) / 1e4


def simuler(signal: np.ndarray, m: Marche, debut=P.DEBUT_TEST, frais: float = 1.0, pas: int = P.PAS_REEQUILIBRAGE,
            delai: int = P.DELAI_EXECUTION) -> Resultat:
    """signal[i] doit être connu au relevé i. Les poids s'appliquent à partir du relevé i + délai."""
    i0 = int(m.jours.searchsorted(debut))
    n = len(m.jours)
    decisions = np.arange(i0, n - delai, pas)
    w = positions(signal, m, decisions)
    detenu, echange, cout = np.zeros((n, len(P.DEVISES))), np.zeros(n), np.zeros(n)
    avant = np.zeros(len(P.DEVISES))
    for k, d in enumerate(decisions):
        e = d + delai                                  # exécution au relevé e : gagne à partir de e + 1
        fin = decisions[k + 1] + delai if k + 1 < len(decisions) else n - 1
        detenu[e + 1:fin + 1] = w[k]
        mouvement = np.abs(w[k] - avant)
        echange[e], cout[e] = mouvement.sum() / 2, (mouvement * FRAIS).sum() * frais
        avant = w[k]
    change, porte = (detenu * m.change).sum(1), (detenu * m.portage).sum(1)
    c = slice(i0, n)
    return Resultat(m.jours[c], (change + porte - cout)[c], (change + porte)[c], cout[c], porte[c], detenu[c], echange[c])


# --- Signaux comparés ---------------------------------------------------------------
def signal_macro(score: pd.DataFrame, m: Marche) -> np.ndarray:
    """Le score du jour i est calculé à l'heure même du relevé i."""
    return score.reindex(m.jours)[P.DEVISES].to_numpy()


def signal_portage(m: Marche) -> np.ndarray:
    return m.taux.copy()


def signal_tendance(m: Marche, fenetre: int = 63) -> np.ndarray:
    s = np.full_like(m.prix, np.nan)
    s[fenetre:] = m.prix[fenetre:] - m.prix[:-fenetre]
    return s


def signal_panier(m: Marche) -> np.ndarray:
    """Acheteur des sept devises à parts égales contre dollar."""
    s = np.ones_like(m.prix)
    s[:, P.DEVISES.index("USD")] = -7.0
    return s


# --- Mesures ------------------------------------------------------------------------
def _norm_cdf(x: float) -> float:
    from math import erf, sqrt
    return 0.5 * (1 + erf(x / sqrt(2)))


def mesures(r: np.ndarray, jours: pd.DatetimeIndex, echange: np.ndarray | None = None) -> dict:
    n = len(r)
    if n < 40 or r.std() == 0:
        return {}
    an = P.JOURS_AN
    cumul = np.cumprod(1 + r)
    sommet = np.maximum.accumulate(np.r_[1.0, cumul])[1:]
    creux = cumul / sommet - 1
    sharpe = r.mean() / r.std(ddof=1) * np.sqrt(an)
    z = (r - r.mean()) / r.std()
    asym, aplat, sr = (z ** 3).mean(), (z ** 4).mean(), r.mean() / r.std(ddof=1)
    psr = _norm_cdf(sr * np.sqrt(n - 1) / np.sqrt(max(1 - asym * sr + (aplat - 1) / 4 * sr ** 2, 1e-9)))
    bas, haut = intervalle_sharpe(r)
    sortie = {"rendement": float(cumul[-1] ** (an / n) - 1), "volatilite": float(r.std(ddof=1) * np.sqrt(an)),
              "sharpe": float(sharpe), "sharpe_bas": bas, "sharpe_haut": haut, "proba_positif": float(psr),
              "perte_max": float(creux.min()), "mois_gagnants": float(
                  (pd.Series(r, jours).groupby(jours.to_period("M")).sum() > 0).mean()), "jours": n}
    if echange is not None:
        sortie["rotation"] = float(echange.sum() / n * an)
    return sortie


def intervalle_sharpe(r: np.ndarray, tirages: int = 1000, bloc: int = 21) -> tuple[float, float]:
    """Intervalle à 90 % par tirage de blocs d'un mois : garde la dépendance entre jours voisins."""
    alea = np.random.default_rng(P.GRAINE)
    n, nb = len(r), int(np.ceil(len(r) / bloc))
    departs = alea.integers(0, n, (tirages, nb))
    idx = (departs[:, :, None] + np.arange(bloc)).reshape(tirages, -1)[:, :n] % n
    e = r[idx]
    s = e.mean(1) / e.std(1, ddof=1) * np.sqrt(P.JOURS_AN)
    return float(np.quantile(s, 0.05)), float(np.quantile(s, 0.95))


def couper(jours: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    dev = np.asarray(jours <= P.FIN_DEVELOPPEMENT)
    return {"tout": np.ones(len(jours), bool), "developpement": dev, "verification": ~dev}


def hasard(signal: np.ndarray, m: Marche, tirages: int = 500) -> dict[str, np.ndarray]:
    """Même signal, décalé au hasard dans le temps : garde sa forme, détruit son information."""
    alea = np.random.default_rng(P.GRAINE)
    i0 = int(m.jours.searchsorted(P.DEBUT_TEST))
    utile, sortie = signal[i0:], {"tout": [], "developpement": [], "verification": []}
    for _ in range(tirages):
        s = signal.copy()
        s[i0:] = np.roll(utile, int(alea.integers(126, len(utile) - 126)), axis=0)[:, alea.permutation(utile.shape[1])]
        r = simuler(s, m)
        for nom, c in couper(r.jours).items():
            x = r.net[c]
            sortie[nom].append(x.mean() / x.std() * np.sqrt(P.JOURS_AN))
    return {k: np.array(v) for k, v in sortie.items()}


def pouvoir_de_classement(signal: np.ndarray, m: Marche, horizon: int, debut=P.DEBUT_TEST) -> pd.Series:
    """Corrélation de rang entre le score et le rendement suivant, sur périodes disjointes."""
    i0 = int(m.jours.searchsorted(debut))
    lignes = {}
    for i in range(i0, len(m.jours) - horizon - 1, horizon):
        futur = m.prix[i + 1 + horizon] - m.prix[i + 1]
        s = signal[i]
        if np.isnan(s).any() or np.ptp(futur) == 0 or np.ptp(s) == 0:
            continue
        a, b = pd.Series(s).rank(), pd.Series(futur).rank()
        lignes[m.jours[i]] = np.corrcoef(a, b)[0, 1]
    return pd.Series(lignes)


def scores_avec(ev, jours, facteur: float) -> pd.DataFrame:
    return modele.scorer(ev, jours, {k: v * facteur for k, v in P.DEMI_VIES.items()}).score
