"""Communiqués « Euro-indicateurs » d'Eurostat : date exacte et chiffre du jour même."""
from __future__ import annotations

import html
import re
from functools import lru_cache

import pandas as pd

from . import calendriers, http

_N = "estatsearchportlet_WAR_estatsearchportlet_INSTANCE_OaTpFrwlabNK"
_FLUX = (f"https://ec.europa.eu/eurostat/news/euro-indicators?p_p_id={_N}&p_p_lifecycle=2"
         f"&p_p_state=normal&p_p_mode=view&p_p_resource_id=atom&p_p_cacheability=cacheLevelPage"
         f"&_{_N}_collection=CAT_PREREL&_{_N}_sort=lastUpdateDate"
         f"&_{_N}_pageNumber={{page}}&_{_N}_pageSize=100")


@lru_cache(maxsize=1)
def communiques() -> pd.DataFrame:
    """Tous les communiqués : date de publication, titre, résumé, lien."""
    lignes, page = [], 1
    while page <= (3 if calendriers.DEPUIS is not None else 60):
        # Les pages glissent à chaque nouveau communiqué : seules les premières expirent vite.
        s = http.texte(_FLUX.format(page=page), validite=12 * 3600 if page <= 2 else 30 * http.JOUR)
        entrees = re.findall(r"<entry>(.*?)</entry>", s, re.S)
        for e in entrees:
            def champ(balise):
                m = re.search(rf"<{balise}[^>]*>(.*?)</{balise}>", e, re.S)
                return re.sub(r"\s+", " ", html.unescape(html.unescape(m.group(1)))).strip() if m else ""
            lignes.append((champ("published"), champ("title"), champ("summary"), champ("id")))
        if len(entrees) < 100:
            break
        page += 1
    d = pd.DataFrame(lignes, columns=["publie", "titre", "resume", "lien"]).drop_duplicates("lien")
    d["publie"] = pd.to_datetime(d["publie"], utc=True)
    return d.sort_values("publie").reset_index(drop=True)
