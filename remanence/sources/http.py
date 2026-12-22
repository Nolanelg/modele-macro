"""Client HTTP poli : cache disque, débit limité par site, reprises espacées.

Règles suivies :
* une seule requête à la fois par site, avec un délai minimal entre deux ;
* tout est mis en cache, rien n'est retéléchargé avant expiration ;
* un refus (401, 403, 404) n'est jamais contourné ni répété.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

from ..chemins import CACHE

AGENT = "Remanence/1.0 (modele macro local, usage personnel)"

# Délai minimal, en secondes, entre deux requêtes vers un même site.
DELAIS = {
    "www.ons.gov.uk": 0.8,
    "sdmx.oecd.org": 3.0,
    "www150.statcan.gc.ca": 0.12,
    "www.abs.gov.au": 0.5,
    "www.stats.govt.nz": 0.6,
    "ec.europa.eu": 0.5,
}
DELAI_DEFAUT = 0.4
JOUR = 86400
JAMAIS = 10**12


class SourceIndisponible(RuntimeError):
    """La source n'a pas répondu, ou a refusé la requête."""


_verrous: dict[str, threading.Lock] = {}
_dernier: dict[str, float] = {}
_verrou_global = threading.Lock()
_session = threading.local()
journal: list[dict] = []


def _obtenir_session() -> requests.Session:
    if not hasattr(_session, "s"):
        s = requests.Session()
        s.headers.update({"User-Agent": AGENT, "Accept-Language": "en,fr;q=0.8"})
        _session.s = s
    return _session.s


def _attendre(hote: str) -> None:
    with _verrou_global:
        verrou = _verrous.setdefault(hote, threading.Lock())
    with verrou:
        reste = _dernier.get(hote, 0.0) + DELAIS.get(hote, DELAI_DEFAUT) - time.monotonic()
        if reste > 0:
            time.sleep(reste)
        _dernier[hote] = time.monotonic()


def chemin_cache(url: str) -> Path:
    hote = urlsplit(url).netloc
    return CACHE / hote / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".bin")


def telecharger(url: str, validite: float = JOUR, essais: int = 3, delai: int = 90,
                accepter_404: bool = False, entetes: dict | None = None) -> bytes:
    """Renvoie le contenu de l'URL, depuis le cache s'il a moins de `validite` secondes."""
    fichier = chemin_cache(url)
    if fichier.exists() and time.time() - fichier.stat().st_mtime < validite:
        return fichier.read_bytes()
    hote = urlsplit(url).netloc
    erreur = ""
    for essai in range(essais):
        _attendre(hote)
        try:
            rep = _obtenir_session().get(url, timeout=delai, headers=entetes)
        except requests.RequestException as exc:
            erreur = type(exc).__name__
            time.sleep(2 * (essai + 1))
            continue
        if rep.status_code == 200:
            fichier.parent.mkdir(parents=True, exist_ok=True)
            tmp = fichier.with_suffix(f".tmp{threading.get_ident()}")
            tmp.write_bytes(rep.content)
            tmp.replace(fichier)
            journal.append({"url": url, "octets": len(rep.content)})
            return rep.content
        erreur = f"HTTP {rep.status_code}"
        if rep.status_code == 404 and accepter_404:
            fichier.parent.mkdir(parents=True, exist_ok=True)
            fichier.write_bytes(b"")
            return b""
        if rep.status_code in (400, 401, 403, 404, 410):
            break
        time.sleep(3 * (essai + 1))
    if fichier.exists():  # mieux vaut une copie datée, signalée, qu'un trou
        journal.append({"url": url, "perime": True, "erreur": erreur})
        return fichier.read_bytes()
    raise SourceIndisponible(f"{hote} : {erreur} ({url})")


def texte(url: str, codage: str = "utf-8", **kw) -> str:
    return telecharger(url, **kw).decode(codage, errors="replace")


def en_json(url: str, **kw):
    return json.loads(telecharger(url, **kw).decode("utf-8-sig"))
