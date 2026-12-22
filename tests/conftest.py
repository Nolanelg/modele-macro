import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(scope="session")
def donnees():
    from remanence import instantane
    return instantane.lire()


@pytest.fixture(scope="session")
def annonces(donnees):
    from remanence import modele
    return modele.surprises(donnees.evenements)
