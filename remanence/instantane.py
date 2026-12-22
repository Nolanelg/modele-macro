"""Lecture et écriture de l'instantané : les données traitées, livrées avec l'application."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

import pandas as pd

from .chemins import INSTANTANE

TABLES = ("changes_h10", "changes_bce", "taux_2a", "taux_directeurs")


@dataclass
class Donnees:
    evenements: pd.DataFrame
    changes_h10: pd.DataFrame
    changes_bce: pd.DataFrame
    taux_2a: pd.DataFrame
    taux_directeurs: pd.DataFrame
    provenance: dict = field(default_factory=dict)

    def copie(self) -> "Donnees":
        return Donnees(self.evenements.copy(), self.changes_h10.copy(), self.changes_bce.copy(),
                       self.taux_2a.copy(), self.taux_directeurs.copy(), dict(self.provenance))


def lire(dossier=INSTANTANE) -> Donnees:
    e = pd.read_csv(dossier / "evenements.csv.gz", dtype={"periode": str})
    e["publie"] = pd.to_datetime(e["publie"], utc=True)
    t = {n: pd.read_csv(dossier / f"{n}.csv.gz", index_col=0, parse_dates=True) for n in TABLES}
    prov = json.loads((dossier / "provenance.json").read_text(encoding="utf-8"))
    return Donnees(e, provenance=prov, **t)


def ecrire(d: Donnees, dossier=INSTANTANE) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    gz = {"method": "gzip", "mtime": 0}  # même contenu -> même fichier, l'historique git reste léger
    e = d.evenements.sort_values(["indicateur", "publie", "periode"], kind="stable")
    e["publie"] = e["publie"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    e.to_csv(dossier / "evenements.csv.gz", index=False, float_format="%.6g", compression=gz)
    for n in TABLES:
        getattr(d, n).to_csv(dossier / f"{n}.csv.gz", float_format="%.7g", compression=gz)
    (dossier / "provenance.json").write_text(json.dumps(d.provenance, ensure_ascii=False, indent=1), encoding="utf-8")
