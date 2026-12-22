"""Contrôles sur l'instantané livré : des données réelles, datées, sans trou caché."""
import pandas as pd

from remanence import parametres as P
from remanence.indicateurs import INDICATEURS


def test_chaque_indicateur_est_alimente(donnees):
    n = donnees.evenements.groupby("indicateur").size()
    assert set(n.index) == set(INDICATEURS) and n.min() >= 70
    for dev in P.DEVISES:
        cats = {i.categorie for i in INDICATEURS.values() if i.devise == dev}
        assert {"taux", "inflation", "croissance", "enquetes"} <= cats


def test_pas_de_doublon_ni_de_valeur_vide(donnees):
    e = donnees.evenements
    assert not e.duplicated(["indicateur", "periode"]).any()
    assert e["valeur"].notna().all() and e["publie"].notna().all()


def test_une_annonce_suit_toujours_sa_periode(donnees):
    e = donnees.evenements
    for code, d in e.groupby("indicateur"):
        ind = INDICATEURS[code]
        if ind.categorie == "taux":
            continue
        fin = pd.PeriodIndex(d["periode"], freq=ind.frequence)
        # les enquêtes peuvent sortir pendant leur mois de référence, jamais avant son début
        borne = fin.start_time if ind.categorie == "enquetes" or code == "EUR.cpi" else fin.end_time
        assert (d["publie"].dt.tz_localize(None).to_numpy() > borne.to_numpy()).all(), code


def test_chiffres_connus(donnees):
    """Quelques premières publications que tout le monde peut vérifier."""
    e = donnees.evenements.set_index(["indicateur", "periode"])
    attendus = {("EUR.cpi", "2022-10"): (10.7, "2022-10-31"), ("GBP.cpi", "2022-10"): (11.1, "2022-11-16"),
                ("USD.nfp", "2020-04"): (-20500, "2020-05-08"), ("USD.chomage", "2020-04"): (14.7, "2020-05-08"),
                ("EUR.pib", "2020Q2"): (-12.1, "2020-07-31"), ("USD.cpi", "2021-04"): (0.9, "2021-05-12"),
                ("USD.taux", "2022-06-15"): (0.75, "2022-06-15"), ("CHF.taux", "2015-01-15"): (-0.5, "2015-01-15")}
    for cle, (valeur, jour) in attendus.items():
        r = e.loc[cle]
        assert abs(r["valeur"] - valeur) <= max(0.06, abs(valeur) * 0.003), (cle, r["valeur"])
        assert str(r["publie"].date()) == jour, (cle, r["publie"])


def test_les_deux_sources_de_change_concordent(donnees):
    a, b = donnees.changes_h10.dropna(), donnees.changes_bce.dropna()
    j = a.index.intersection(b.index)
    ecart = (a.loc[j] / b.loc[j, a.columns] - 1).abs()
    assert ecart.median().max() < 0.004


def test_pas_de_prix_du_futur(donnees):
    genere = pd.Timestamp(donnees.provenance["genere"]).tz_localize(None)
    assert donnees.changes_h10.index.max() <= genere and donnees.taux_2a.index.max() <= genere
