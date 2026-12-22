"""Millésimes : chaque chiffre tel qu'il était connu à l'époque, avant révision.

* OCDE, « Short-term economic statistics revisions » : une photographie par mois
  depuis 1999, pour toutes les zones suivies.
* Fed de Philadelphie, « Real-Time Data Set for Macroeconomists » : une photographie
  par mois pour l'emploi, le prix à la consommation et la production américains.
"""
from __future__ import annotations

import io
import re
import zipfile

import numpy as np
import pandas as pd

from . import http

ZONES_OCDE = {"USD": "USA", "EUR": "EA20", "GBP": "GBR", "JPY": "JPN",
              "CHF": "CHE", "CAD": "CAN", "AUD": "AUS", "NZD": "NZL"}
_OCDE = ("https://sdmx.oecd.org/public/rest/data/"
         "OECD.SDD.STES,DSD_STES_REVISIONS@DF_STES_REVISIONS,4.0/{zone}.{freq}.{mesure}....?format=csvfile"
         "&startPeriod=1995-01")


def _periode(s: pd.Series) -> pd.PeriodIndex:
    ex = str(s.iloc[0])
    return pd.PeriodIndex(s.astype(str).str.replace("-Q", "Q"), freq="Q" if "Q" in ex else "M")


def ocde(devise: str, mesure: str, freq: str, zone: str | None = None,
         activite: str | None = None) -> pd.DataFrame:
    """Tableau période × édition des valeurs publiées. L'édition est un mois."""
    url = _OCDE.format(zone=zone or ZONES_OCDE[devise], freq=freq, mesure=mesure)
    d = pd.read_csv(io.BytesIO(http.telecharger(url, validite=6 * http.JOUR, delai=170)),
                    usecols=["ACTIVITY", "UNIT_MEASURE", "EDITION", "TIME_PERIOD", "OBS_VALUE"])
    if activite:
        d = d[d["ACTIVITY"] == activite]
    d = d.dropna(subset=["OBS_VALUE"])
    t = d.pivot_table(index="TIME_PERIOD", columns="EDITION", values="OBS_VALUE", aggfunc="first")
    t.index = _periode(pd.Series(t.index))
    t.columns = pd.PeriodIndex([f"{str(c)[:4]}-{str(c)[4:6]}" for c in t.columns], freq="M")
    return t.sort_index().sort_index(axis=1)


_PHILLY = "https://www.philadelphiafed.org"
FICHIERS_PHILLY = {"EMPLOY": "employMvMd", "PCPIX": "pcpixMvMd", "PCPI": "pcpiMvMd", "IPT": "iptMvMd"}


def _sans_proprietes(brut: bytes) -> io.BytesIO:
    """Certains classeurs portent une date de modification illisible : on retire cette fiche."""
    sortie = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(brut)) as avant, zipfile.ZipFile(sortie, "w") as apres:
        for nom in avant.namelist():
            contenu = avant.read(nom)
            if nom == "docProps/core.xml":
                contenu = re.sub(rb"<dcterms:(created|modified)[^>]*>.*?</dcterms:\1>", b"", contenu, flags=re.S)
            apres.writestr(nom, contenu)
    sortie.seek(0)
    return sortie


def philadelphie(code: str) -> pd.DataFrame:
    """Tableau période × mois du millésime, d'après le fichier mensuel de la Fed de Philadelphie."""
    page = http.texte(f"{_PHILLY}/surveys-and-data/real-time-data-research/{code.lower()}",
                      validite=5 * http.JOUR)
    lien = next(l for l in re.findall(r'href="([^"]+\.xlsx[^"]*)"', page)
                if FICHIERS_PHILLY[code].lower() in l.lower())
    brut = http.telecharger(_PHILLY + lien.replace("&amp;", "&"), validite=5 * http.JOUR)
    d = pd.read_excel(_sans_proprietes(brut), na_values=["#N/A"])
    col = d.iloc[:, 0]
    d.index = pd.PeriodIndex(col if pd.api.types.is_datetime64_any_dtype(col)
                             else col.astype(str).str.replace(":", "-").str[:7], freq="M")
    d = d.iloc[:, 1:].apply(pd.to_numeric, errors="coerce")
    colonnes = []
    for c in d.columns:
        a, m = re.match(rf"{code}(\d\d)M(\d+)", str(c)).groups()
        annee = int(a) + (1900 if int(a) > 50 else 2000)
        colonnes.append(pd.Period(year=annee, month=int(m), freq="M"))
    d.columns = pd.PeriodIndex(colonnes)
    return d.sort_index(axis=1)


def enquete_philadelphie() -> pd.Series:
    """Indice d'activité générale de l'enquête manufacturière (corrigé des saisons)."""
    page = http.texte(f"{_PHILLY}/surveys-and-data/regional-economic-analysis/mbos-historical-data",
                      validite=5 * http.JOUR)
    brut = http.texte(f"{_PHILLY}/-/media/FRBP/Assets/Surveys-And-Data/MBOS/Historical-Data/"
                      "Diffusion-Indexes/bos_dif.csv", validite=5 * http.JOUR)
    d = pd.read_csv(io.StringIO(brut))
    dates = pd.to_datetime(d["DATE"], format="%b-%y")
    dates = dates.where(dates.dt.year < 2060, dates - pd.DateOffset(years=100))
    return pd.Series(d["GAC"].astype(float).values, index=pd.PeriodIndex(dates, freq="M")).dropna()


__all__ = ["ocde", "philadelphie", "enquete_philadelphie", "ZONES_OCDE", "np"]
