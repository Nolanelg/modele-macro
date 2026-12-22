"""L'application affiche-t-elle bien ce que Python a calculé, et le serveur local est-il fermé au reste du monde ?"""
import http.client
import json
import shutil
import subprocess
import threading
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from remanence import parametres as P
from remanence import reactions
from remanence.chemins import APPLICATION

DEBUT_EXPORT = pd.Timestamp("2003-01-01", tz="UTC")  # l'application ne reçoit pas les annonces plus anciennes
ICI = Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def navigateur():
    if not shutil.which("node"):
        pytest.skip("Node n'est pas installé")
    r = subprocess.run(["node", str(ICI / "verifier_calculs.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_le_score_affiche_est_la_somme_des_effets_restants(navigateur):
    ecarts = [abs(x["somme"] - x["score"]) for x in navigateur["scores"] if x["score"] is not None]
    assert len(ecarts) > 100
    assert max(ecarts) < 0.03, "le détail affiché doit retomber sur le score (aux arrondis près)"


def test_cas_comparables_identiques_dans_python_et_le_navigateur(navigateur):
    z = np.array(navigateur["grille"])
    for x in navigateur["comparables"]:
        assert reactions.comparables(z, x["c"]).tolist() == x["garde"], x["c"]


def test_reactions_identiques_dans_python_et_le_navigateur(navigateur, donnees, annonces):
    m = reactions.mesurer(annonces, donnees.changes_h10, donnees.taux_2a)
    for code, attendu in navigateur["pentes"].items():
        for h, js in zip((0, 5, 20), attendu):
            py = pente_python(m, code, h)
            assert py["n"] == js["n"], (code, h)
            assert py["pente"] == pytest.approx(js["pente"], abs=2e-3), (code, h)
            assert py["erreur"] == pytest.approx(js["erreur"], rel=0.03), (code, h)


def pente_python(m, code, h):
    e, r = m["evenements"], m["panier"]
    garde = ((e["indicateur"] == code) & e["z"].notna() & (e["publie"] >= DEBUT_EXPORT)).to_numpy()
    mois = e["publie"].dt.year * 12 + e["publie"].dt.month
    return reactions.pente(e["z"].to_numpy(float)[garde], r[garde, h], mois.to_numpy()[garde])


def test_les_fichiers_de_l_application_viennent_des_donnees_locales(donnees):
    t = (APPLICATION / "donnees" / "reglages.js").read_text(encoding="utf-8")
    r = json.loads(t[t.index("{", t.index("reglages")):].rstrip().rstrip(";"))
    assert r["dernierPrix"] == str(donnees.changes_h10.dropna(how="all").index[-1].date())
    assert r["devises"] == list(P.DEVISES)
    assert pd.Timestamp(r["calculeAu"]) >= pd.Timestamp(donnees.provenance["genere"]) - pd.Timedelta(minutes=5)


@pytest.fixture(scope="module")
def serveur():
    from remanence.serveur import creer
    s = creer(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1]
    s.shutdown()
    s.server_close()


def demander(port, chemin, methode="GET", **entetes):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(methode, chemin, headers=entetes)
    r = c.getresponse()
    return r.status, r.read()


def test_le_serveur_sert_l_application(serveur):
    code, corps = demander(serveur, "/")
    assert code == 200 and "Rémanence" in corps.decode()
    assert json.loads(demander(serveur, "/api/etat")[1])["application"] == "remanence"


@pytest.mark.parametrize("chemin", ["/../README.md", "/%2e%2e/README.md", "/js/../../requirements.txt", "/..%5CREADME.md", "//etc/passwd", "/donnees/"])
def test_le_serveur_ne_sort_pas_de_son_dossier(serveur, chemin):
    assert demander(serveur, chemin)[0] == 404


def test_le_serveur_refuse_les_autres_sites(serveur):
    assert demander(serveur, "/", Host="exemple.com")[0] == 403
    assert demander(serveur, "/api/actualiser", "POST")[0] == 403
    assert demander(serveur, "/api/actualiser", "POST", **{"X-Remanence": "1", "Origin": "https://exemple.com"})[0] == 403
