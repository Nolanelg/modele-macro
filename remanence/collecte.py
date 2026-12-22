"""Interroge les sources et met à jour l'instantané.

Une source en panne ne bloque rien : on garde sa dernière copie et on le signale
dans provenance.json, que l'application affiche.
"""
from __future__ import annotations

import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from . import evenements, instantane
from .chemins import INSTANTANE
from .indicateurs import INDICATEURS
from .sources import calendriers, enquetes, prix

RANG = {"exacte": 0, "calculee": 1, "prudente": 2}


def _maintenant() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fusionner(ancien: pd.DataFrame | None, neuf: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par période : la date la plus sûre, puis la ligne complète, puis la plus récente."""
    if ancien is None or ancien.empty:
        return neuf
    d = pd.concat([ancien.assign(_n=1), neuf.assign(_n=0)], ignore_index=True)
    d["_q"], d["_p"] = d["q_date"].map(RANG), d["precedent"].isna().astype(int)
    d = d.sort_values(["indicateur", "periode", "_q", "_p", "_n"], kind="stable")
    d = d.drop_duplicates(["indicateur", "periode"], keep="first").drop(columns=["_n", "_q", "_p"])
    return d.sort_values(["indicateur", "publie"]).reset_index(drop=True)


def _taux_deux_ans(devise):
    return prix.TAUX[devise]()


def collecter(complet: bool = False, dire=print) -> instantane.Donnees:
    ancien = None
    if (INSTANTANE / "evenements.csv.gz").exists():
        ancien = instantane.lire()
    calendriers.DEPUIS = None
    if ancien is not None and not complet:
        calendriers.DEPUIS = ancien.evenements["publie"].max().tz_localize(None).normalize() - pd.Timedelta(days=45)
    for memo in (calendriers._gdpnow_memo, calendriers.statcan, evenements.eurostat.communiques):
        memo.cache_clear()
    prov = dict(ancien.provenance) if ancien is not None else {}
    prov.setdefault("prix", {})
    prov.setdefault("annonces", {})

    def noter(groupe, cle, etat, derniere=None, erreur=None):
        fiche = prov[groupe].setdefault(cle, {})
        fiche["etat"] = etat
        if etat == "a_jour":
            fiche.pop("erreur", None)
            fiche["recupere"] = _maintenant()
        if derniere is not None:
            fiche["derniere"] = str(derniere)
        if erreur:
            fiche["erreur"] = erreur[:160]

    def tenter(groupe, cle, action, secours):
        try:
            d = action()
            noter(groupe, cle, "a_jour", d.dropna(how="all").index[-1].date())
            dire(f"  {cle} : à jour")
            return d
        except Exception as e:  # une source muette ne doit pas empêcher les autres
            noter(groupe, cle, "ancienne_copie", erreur=f"{type(e).__name__} : {e}")
            dire(f"  {cle} : indisponible, dernière copie gardée")
            return secours

    dire("Prix et taux")
    with ThreadPoolExecutor(6) as ex:
        h10 = ex.submit(tenter, "prix", "changes_h10", prix.changes_h10, getattr(ancien, "changes_h10", None))
        bce = ex.submit(tenter, "prix", "changes_bce", prix.changes_bce, getattr(ancien, "changes_bce", None))
        bri = ex.submit(tenter, "prix", "taux_directeurs", _taux_directeurs, getattr(ancien, "taux_directeurs", None))
        deux = {k: ex.submit(tenter, "prix", f"2a_{k}", lambda k=k: _taux_deux_ans(k)[["2a"]],
                             ancien.taux_2a[[k]].rename(columns={k: "2a"}) if ancien is not None and k in ancien.taux_2a else None)
                for k in prix.TAUX}
        h10, bce, bri = h10.result(), bce.result(), bri.result()
        deux = {k: f.result() for k, f in deux.items()}
    if h10 is None or bri is None:
        raise RuntimeError("Les changes ou les taux directeurs sont indisponibles et aucune copie n'existe encore.")
    taux2 = pd.DataFrame({k: v["2a"] for k, v in deux.items() if v is not None}).loc["1999":]

    dire("Annonces")

    def une(code):
        try:
            d = evenements.construire(code, bri, deux)
            derniere = d["periode"].iloc[-1]
            noter("annonces", code, "a_jour", derniere)
            dire(f"  {code} : {len(d)} annonces, dernière période {derniere}")
            return d
        except Exception as e:
            noter("annonces", code, "ancienne_copie", erreur=f"{type(e).__name__} : {e}")
            dire(f"  {code} : indisponible, dernière copie gardée")
            return None
    with ThreadPoolExecutor(6) as ex:
        lots = [x for x in ex.map(une, INDICATEURS) if x is not None]
    neuf = pd.concat(lots, ignore_index=True) if lots else None
    if neuf is None and ancien is None:
        raise RuntimeError("Aucune annonce n'a pu être récupérée.")
    e = ancien.evenements if neuf is None else fusionner(None if ancien is None or complet else ancien.evenements, neuf)
    prov["genere"] = _maintenant()
    d = instantane.Donnees(e, h10, bce if bce is not None else h10.iloc[:0], taux2.sort_index(), bri, prov)
    instantane.ecrire(d)
    return d


def _taux_directeurs() -> pd.DataFrame:
    """BRI, sauf l'euro : taux de dépôt depuis octobre 2008, car c'est lui qui rémunère la position."""
    t = prix.taux_directeurs()
    depot = enquetes.taux_depot_bce()
    t = t.rename(columns={"EUR": "EUR_refi"})
    t["EUR"] = t["EUR_refi"]
    apres = t.index >= "2008-10-15"
    t.loc[apres, "EUR"] = depot.reindex(t.index[apres]).values
    return t.ffill()
