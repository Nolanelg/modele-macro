"""Le dépôt ne contient que des données librement republiables, et l'application sait s'en contenter."""
import json
import subprocess

import pandas as pd
import pytest

from remanence import collecte, droits, export, instantane
from remanence.chemins import DONNEES, LIVREES, RACINE
from remanence.indicateurs import INDICATEURS


def suivis():
    r = subprocess.run(["git", "ls-files"], cwd=RACINE, capture_output=True, text=True)
    if r.returncode:
        pytest.skip("hors d'un dépôt git")
    return r.stdout.splitlines()


def test_chaque_serie_a_une_origine_et_des_droits():
    assert set(INDICATEURS) <= set(droits.ORIGINES)
    assert {s for x in droits.ORIGINES.values() for s in x} == set(droits.SOURCES)
    assert all(s.lien.startswith("https://") and s.mention for s in droits.SOURCES.values())


def test_l_extrait_livre_ne_contient_que_des_series_republiables():
    d = instantane.lire(LIVREES)
    series = set(d.evenements["indicateur"]) | {f"2a_{c}" for c in d.taux_2a}
    series |= set(d.provenance["annonces"]) | set(d.provenance["prix"])
    assert series and all(droits.republiable(s) for s in series)
    assert {"USD.cpi", "USD.nfp", "2a_CAD", "2a_GBP", "2a_CHF", "GBP.confiance"}.isdisjoint(series)


def test_aucune_copie_complete_dans_git():
    f = suivis()
    assert not [x for x in f if x.startswith(("donnees/instantane/", "donnees/cache/", "application/donnees/"))]
    assert {x.split("/")[1] for x in f if x.startswith("donnees/")} == {"livrees", "SOURCES.md"}


def test_le_document_des_sources_est_a_jour():
    assert (DONNEES / "SOURCES.md").read_text(encoding="utf-8") == droits.document()


def test_l_extrait_correspond_a_la_copie_complete(donnees):
    """Ce qui est livré est un simple sous-ensemble : mêmes chiffres, sans retouche."""
    d = instantane.lire(LIVREES)
    cle = ["indicateur", "periode"]
    e = d.evenements.merge(donnees.evenements, on=cle, suffixes=("", "_c"))
    assert len(e) == len(d.evenements)
    exactes = e[(e["q_date"] == "exacte") & (e["q_valeur"] == "premiere") & e["valeur"].eq(e["valeur_c"])]
    assert len(exactes) >= 0.99 * ((e["q_date"] == "exacte") & (e["q_valeur"] == "premiere")).sum()


def test_premier_lancement_sans_aucune_source(tmp_path, monkeypatch):
    """Tout en panne : une erreur claire, et rien d'écrit qui passerait pour une copie complète."""
    monkeypatch.setattr(collecte, "INSTANTANE", tmp_path / "vide")
    monkeypatch.setattr(instantane, "existe", lambda dossier=tmp_path / "vide": (dossier / "provenance.json").exists())
    ecrits = []
    monkeypatch.setattr(instantane, "ecrire", lambda *a, **k: ecrits.append(a))

    def panne(*a, **k):
        raise OSError("hors ligne")
    for module, nom in ((collecte.prix, "changes_h10"), (collecte.prix, "changes_bce"), (collecte.prix, "taux_directeurs"),
                        (collecte, "_taux_deux_ans"), (collecte.evenements, "construire")):
        monkeypatch.setattr(module, nom, panne)
    with pytest.raises(RuntimeError, match="Internet"):
        collecte.collecter(dire=lambda *a: None)
    assert not ecrits


def test_l_application_se_calcule_avec_l_extrait_seul(tmp_path, monkeypatch):
    monkeypatch.setattr(export, "SORTIE_APP", tmp_path)
    d = instantane.lire(LIVREES)
    export.exporter(d, pd.Timestamp(d.provenance["genere"]), dire=lambda *a: None)
    for nom in ("reglages", "scores", "evenements", "reactions", "prix", "essai", "controle"):
        t = (tmp_path / f"{nom}.js").read_text(encoding="utf-8")
        json.loads(t[t.index("{", t.index(nom)):].rstrip().rstrip(";"))
