import numpy as np
import pandas as pd
import pytest

from remanence import essai, evenements, modele, reactions
from remanence import parametres as P


def _annonce(z, publie, devise="USD", categorie="inflation"):
    return {"indicateur": f"{devise}.x", "periode": "p", "publie": pd.Timestamp(publie, tz="UTC"), "z": z,
            "devise": devise, "categorie": categorie}


@pytest.mark.parametrize("categorie", list(P.CATEGORIES))
def test_demi_vie(categorie):
    jours = pd.bdate_range("2020-01-01", periods=80)
    ev = pd.DataFrame([_annonce(2.0, "2020-01-06 13:30", categorie=categorie)])
    b = modele.scorer(ev, jours).brut["USD"]
    i = jours.get_loc(pd.Timestamp("2020-01-06"))
    assert b.iloc[i - 1] == 0 and b.iloc[i] == pytest.approx(2.0)
    assert b.iloc[i + P.DEMI_VIES[categorie]] == pytest.approx(1.0)


def test_annonces_jumelles_comptent_une_fois():
    jours = pd.bdate_range("2020-01-01", periods=20)
    ev = pd.DataFrame([_annonce(2.0, "2020-01-10 13:30", categorie="emploi"),
                       _annonce(1.0, "2020-01-10 13:30", categorie="emploi")])
    assert modele.scorer(ev, jours).brut["USD"].loc["2020-01-10"] == pytest.approx(1.5)


def test_premiere_publication_et_non_la_revision():
    editions = pd.period_range("2020-02", "2020-06", freq="M")
    t = pd.DataFrame(np.nan, pd.period_range("2019-12", "2020-04", freq="M"), editions)
    for j in range(5):                          # chaque édition révise tout de + 0,5 et ajoute un mois
        for i in range(j + 1):
            t.iloc[i, j] = 100 + i + 0.5 * (j - i)
    d = evenements.premieres(t, "difference")
    # avril : première valeur 104 dans l'édition de juin, mars vaut alors 103,5 et non 103
    assert d.loc[pd.Period("2020-04", "M"), "valeur"] == pytest.approx(0.5)
    assert str(d.loc[pd.Period("2020-04", "M"), "edition"]) == "2020-06"
    assert pd.Period("2019-12", "M") not in d.index   # présent dès la première édition : date inconnue


def test_surprise_signee_et_plafonnee(annonces):
    z = annonces.dropna(subset=["z"])
    assert z["z"].abs().max() <= P.PLAFOND_Z
    chomage = z[z["indicateur"] == "USD.chomage"]
    assert (np.sign(chomage["z"]) == -np.sign(chomage["surprise"])).all()
    cpi = z[z["indicateur"] == "USD.cpi"]
    assert (np.sign(cpi["z"]) == np.sign(cpi["surprise"])).all()


def test_le_score_d_une_paire_est_antisymetrique():
    s = pd.DataFrame(np.random.default_rng(0).normal(size=(4, 8)), columns=P.DEVISES)
    p = modele.paires(s)
    assert len(p.columns) == 28 and "EURUSD" in p and "USDJPY" in p and "AUDNZD" in p
    np.testing.assert_allclose(p["EURUSD"], s["EUR"] - s["USD"])


def _marche(n=400):
    alea = np.random.default_rng(3)
    j = pd.bdate_range("2004-06-01", periods=n)
    c = pd.DataFrame(np.exp(np.cumsum(alea.normal(0, 0.005, (n, 7)), 0)), j, [d for d in P.DEVISES if d != "USD"])
    t = pd.DataFrame(2.0, j, P.DEVISES)
    return essai.preparer(c, t)


def test_les_frais_sont_ceux_annonces():
    m = _marche()
    s = np.zeros_like(m.prix)
    s[:, 1], s[:, 0] = 1, -1                    # acheteur d'euro contre dollar, constant
    r = essai.simuler(s, m)
    i = np.flatnonzero(r.frais)[0]
    w = r.poids[i + 1, 1]
    assert r.frais[i] == pytest.approx(w * P.FRAIS_PB["EUR"] / 1e4)
    assert (essai.simuler(s, m, frais=0).net - r.net).sum() == pytest.approx(r.frais.sum())
    np.testing.assert_allclose(r.poids.sum(1), 0, atol=1e-12)


def test_le_portage_est_nul_a_taux_egaux():
    m = _marche()
    s = np.random.default_rng(0).normal(size=m.prix.shape)
    np.testing.assert_allclose(essai.simuler(s, m).portage, 0, atol=1e-12)


def test_trajectoire_part_du_dernier_releve_avant_l_annonce():
    j = pd.bdate_range("2024-06-03", periods=30)
    s = pd.Series(np.arange(30.0), j)
    t = reactions.trajectoires(pd.to_datetime(["2024-06-07 12:30", "2024-06-12 18:00"], utc=True), s, ("12:00", "America/New_York"))
    np.testing.assert_allclose(t[:, 0], [1, 1])      # vendredi - jeudi ; jeudi - mercredi
    np.testing.assert_allclose(t[:, 5], [6, 6])


def test_cas_comparables():
    z = np.array([-2.0, -0.9, 0.1, 0.4, 0.6, 1.0, 1.4, 1.6, 3.0])
    assert list(z[reactions.comparables(z, 1.0)]) == [0.6, 1.0, 1.4]
    assert list(z[reactions.comparables(z, -1.0)]) == [-0.9]
    assert list(z[reactions.comparables(z, 2.5)]) == [1.4, 1.6, 3.0]
    assert list(z[reactions.comparables(z, 0.0)]) == [0.1]


def test_erreur_par_grappes_plus_prudente_si_les_cas_se_repetent():
    alea = np.random.default_rng(5)
    z = np.repeat(alea.normal(size=60), 5)
    r = 0.1 * z + np.repeat(alea.normal(size=60), 5)
    g = np.repeat(np.arange(60), 5)
    assert reactions.pente(z, r, g)["erreur"] > 1.5 * reactions.pente(z, r)["erreur"]
