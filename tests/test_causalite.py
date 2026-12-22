"""La preuve que le modèle n'utilise jamais une information inconnue à la date du calcul.

Principe : on choisit une date de coupure, on détruit tout ce qui est publié ou coté après
(valeurs remplacées par du bruit énorme), on relance le calcul complet, et on exige que
chaque prévision, chaque score et chaque position d'avant la coupure soient identiques au bit
près. Si une seule ligne regardait le futur, le résultat changerait.
"""
import numpy as np
import pandas as pd
import pytest

from remanence import essai, modele
from remanence import parametres as P

COUPURES = ["2009-03-18 16:30", "2016-06-24 16:01", "2021-11-30 17:00", "2025-04-03 12:00"]


def _saccager(d, coupure, alea):
    """Copie des données où tout ce qui suit la coupure est faux."""
    f = d.copie()
    apres = f.evenements["publie"] >= coupure
    n = int(apres.sum())
    for c in ("valeur", "precedent", "mois", "sortant", "attendu"):
        x = f.evenements[c].to_numpy(float, copy=True)
        x[apres] = alea.normal(0, 1e3, n)
        f.evenements[c] = x
    for nom, (h, tz) in {"changes_h10": ("12:00", "America/New_York"), "taux_directeurs": ("00:00", "UTC")}.items():
        t = getattr(f, nom)
        loin = modele.instants(t.index, h, tz) >= coupure
        v = t.to_numpy(float, copy=True)
        v[loin] = np.abs(alea.normal(1, 5, v[loin].shape)) + 0.01
        setattr(f, nom, pd.DataFrame(v, t.index, t.columns))
    return f


@pytest.mark.parametrize("coupure", COUPURES)
def test_detruire_le_futur_ne_change_pas_le_passe(donnees, annonces, coupure):
    coupure = pd.Timestamp(coupure, tz="UTC")
    faux = _saccager(donnees, coupure, np.random.default_rng(1))
    ev2 = modele.surprises(faux.evenements)

    colonnes = ["indicateur", "periode", "publie", "attendu", "surprise", "amplitude", "z"]
    a = annonces.loc[annonces["publie"] < coupure, colonnes].reset_index(drop=True)
    b = ev2.loc[ev2["publie"] < coupure, colonnes].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b, check_exact=True)
    assert a["z"].notna().sum() > 500

    jours = modele.calendrier(pd.Timestamp("2026-12-01", tz="UTC"))
    s1, s2 = modele.scorer(annonces, jours).score, modele.scorer(ev2, jours).score
    avant = modele.instants(jours, "12:00", "America/New_York") <= coupure
    pd.testing.assert_frame_equal(s1[avant], s2[avant], check_exact=True)
    assert not s1[~avant].equals(s2[~avant]), "le futur falsifié aurait dû changer la suite"

    m1 = essai.preparer(donnees.changes_h10, donnees.taux_directeurs)
    m2 = essai.preparer(faux.changes_h10, faux.taux_directeurs)
    releves = modele.instants(m1.jours, "12:00", "America/New_York")
    n = int((releves < coupure).sum())
    r1 = essai.simuler(essai.signal_macro(s1, m1), m1)
    r2 = essai.simuler(essai.signal_macro(s2, m2), m2)
    k = n - (len(m1.jours) - len(r1.jours))
    np.testing.assert_array_equal(r1.poids[:k], r2.poids[:k])
    np.testing.assert_array_equal(r1.net[:k], r2.net[:k])


def test_calcul_au_fil_de_l_eau(donnees, annonces):
    """Recalculer comme si on était à une date passée donne le score affiché aujourd'hui pour cette date."""
    for date in ("2012-09-14 17:00", "2020-04-15 17:00", "2024-08-05 17:00"):
        t = pd.Timestamp(date, tz="UTC")
        alors = modele.surprises(donnees.evenements[donnees.evenements["publie"] <= t])
        s_alors = modele.scorer(alors, modele.calendrier(t)).score.iloc[-1]
        s_aujourdhui = modele.scorer(annonces, modele.calendrier(pd.Timestamp("2026-12-01", tz="UTC"))).score
        np.testing.assert_allclose(s_alors.to_numpy(), s_aujourdhui.loc[s_alors.name].to_numpy(), rtol=1e-12)


def test_une_annonce_entre_au_premier_releve_strictement_posterieur():
    jours = pd.bdate_range("2024-06-03", "2024-06-14")
    midi = modele.instants(jours, "12:00", "America/New_York")
    cas = {
        "2024-06-07 12:30": "2024-06-07",   # emploi américain, 8 h 30 à New York : relevé du jour
        "2024-06-07 16:00": "2024-06-10",   # pile à midi : pas strictement après, donc lundi
        "2024-06-12 18:00": "2024-06-13",   # Fed, 14 h à New York : lendemain
        "2024-06-06 12:15": "2024-06-06",   # BCE, 14 h 15 à Francfort : relevé du jour
        "2024-06-08 03:00": "2024-06-10",   # week-end : lundi
    }
    rang = modele.premier_releve_apres(pd.to_datetime(list(cas), utc=True), midi)
    assert [str(jours[i].date()) for i in rang] == list(cas.values())


def test_le_fixing_bce_precede_les_chiffres_americains():
    """14 h 15 à Francfort tombe avant 8 h 30 à New York : le prix BCE du jour ignore l'annonce."""
    jours = pd.bdate_range("2024-06-03", "2024-06-14")
    bce = modele.instants(jours, "14:15", "Europe/Berlin")
    rang = modele.premier_releve_apres(pd.to_datetime(["2024-06-07 12:30"], utc=True), bce)
    assert str(jours[rang[0]].date()) == "2024-06-10"


def test_les_poids_ne_gagnent_rien_avant_l_execution(donnees):
    """Un signal qui connaîtrait le rendement du lendemain ne doit pas pouvoir l'encaisser."""
    m = essai.preparer(donnees.changes_h10, donnees.taux_directeurs)
    devin = np.zeros_like(m.change)
    devin[:-1] = m.change[1:]                      # rendement entre la décision et l'exécution
    r = essai.simuler(devin, m, frais=0, pas=1)
    lendemain = np.zeros_like(m.change)
    lendemain[:-2] = m.change[2:]                  # rendement qui suit l'exécution : lui, il est gagné
    g = essai.simuler(lendemain, m, frais=0, pas=1)
    assert abs(essai.mesures(r.net, r.jours)["sharpe"]) < 1.5
    assert essai.mesures(g.net, g.jours)["sharpe"] > 10


def test_periodes_dev_et_verification_disjointes():
    j = pd.bdate_range("2021-12-20", "2022-01-10")
    c = essai.couper(j)
    assert not (c["developpement"] & c["verification"]).any() and (c["developpement"] | c["verification"]).all()
    assert j[c["verification"]][0] == pd.Timestamp("2022-01-03") and P.DELAI_EXECUTION >= 1
