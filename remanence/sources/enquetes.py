"""Enquêtes de confiance et prix non révisés (OCDE, Eurostat), taux de la BCE."""
from __future__ import annotations

import io

import pandas as pd

from . import http
from .millesimes import ZONES_OCDE, _periode

_STES = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@{flux},4.0/{cle}?format=csvfile&startPeriod=1995-01"


def _lire(url: str) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(http.telecharger(url, validite=3 * http.JOUR, delai=120)))


def confiance_menages(devise: str) -> pd.Series:
    d = _lire(_STES.format(flux="DF_CS", cle="USA+EA20+GBR+JPN+CHE+CAN+AUS+NZL.M.CCICP......"))
    d = d[d["REF_AREA"] == ZONES_OCDE[devise]].dropna(subset=["OBS_VALUE"])
    return pd.Series(d["OBS_VALUE"].values, index=_periode(d["TIME_PERIOD"])).sort_index()


def climat_industrie(devise: str, freq: str) -> pd.Series:
    d = _lire(_STES.format(flux="DF_BTS", cle="GBR+JPN+CHE+CAN+NZL+AUS..BCICP......"))
    d = d[(d["REF_AREA"] == ZONES_OCDE[devise]) & (d["FREQ"] == freq) & (d["ACTIVITY"] == "C")]
    d = d.dropna(subset=["OBS_VALUE"])
    return pd.Series(d["OBS_VALUE"].values, index=_periode(d["TIME_PERIOD"])).sort_index()


def prix_non_revises(devise: str, poste: str) -> pd.Series:
    """Indice de prix brut : les instituts ne le révisent pas."""
    d = _lire("https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES_COICOP2018@DF_PRICES_C2018_ALL,1.0/"
              f"{ZONES_OCDE[devise]}.M.N.CPI.IX...?format=csvfile&startPeriod=1998-01")
    d = d[(d["EXPENDITURE"] == poste) & (d["ADJUSTMENT"] == "N")].dropna(subset=["OBS_VALUE"])
    return pd.Series(d["OBS_VALUE"].values, index=_periode(d["TIME_PERIOD"])).sort_index()


def ipch_zone_euro() -> pd.Series:
    j = http.en_json("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr"
                     "?format=JSON&unit=I25&coicop18=TOTAL&geo=EA", validite=http.JOUR)
    mois = {v: k for k, v in j["dimension"]["time"]["category"]["index"].items()}
    s = {pd.Period(mois[int(i)], "M"): float(v) for i, v in j["value"].items()}
    return pd.Series(s).sort_index()


def taux_depot_bce() -> pd.Series:
    d = _lire("https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.DFR.LEV?format=csvdata&detail=dataonly")
    s = pd.Series(d["OBS_VALUE"].values, index=pd.to_datetime(d["TIME_PERIOD"])).sort_index()
    return s.reindex(pd.date_range(s.index[0], s.index[-1])).ffill()


def serie_ons(chemin: str) -> tuple[pd.Series, pd.Timestamp]:
    """Série mensuelle de l'ONS et date de sa dernière publication."""
    brut = http.texte(f"https://www.ons.gov.uk/generator?format=csv&uri=/{chemin}", validite=12 * 3600)
    s, sortie = {}, pd.NaT
    for ligne in brut.splitlines():
        a, _, b = ligne.partition(",")
        a, b = a.strip('"'), b.strip('"')
        if a == "Release date":
            sortie = pd.to_datetime(b, format="%d-%m-%Y")
        elif len(a) == 8 and a[:4].isdigit() and a[5:].isalpha():
            s[pd.Period(pd.to_datetime(a.title(), format="%Y %b"), "M")] = float(b)
    return pd.Series(s).sort_index(), sortie
