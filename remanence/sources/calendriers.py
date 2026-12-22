"""Dates et heures exactes de publication, lues sur les sites officiels.

Chaque fonction renvoie une série : période de référence -> horodatage local de
publication (converti en UTC). Une période absente n'a pas de date exacte ; le
modèle lui applique alors une date prudente, plus tardive (voir evenements.py).
"""
from __future__ import annotations

import html
import io
import re
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from . import http

MOIS_EN = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


# Lors d'une mise à jour, l'instantané contient déjà l'historique : on ne redemande aux
# sites que les pages postérieures à cette date. None = tout l'historique.
DEPUIS: pd.Timestamp | None = None


def premiere_annee(defaut: int) -> int:
    return max(defaut, DEPUIS.year - 1) if DEPUIS is not None else defaut


def _brut(page: str) -> str:
    page = re.sub(r"(?s)<(script|style).*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def _utc(jour, heure: str, fuseau: str) -> pd.Timestamp:
    h, m = map(int, heure.split(":"))
    t = pd.Timestamp(jour).normalize() + pd.Timedelta(hours=h, minutes=m)
    return t.tz_localize(fuseau, ambiguous=True, nonexistent="shift_forward").tz_convert("UTC")


def _serie(d: dict) -> pd.Series:
    s = pd.Series(d, dtype="datetime64[ns, UTC]")
    return s.sort_index()


# --- États-Unis -----------------------------------------------------------------
def _gdpnow() -> tuple:
    brut = http.telecharger("https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/"
                            "research-and-data/data/gdpnow/GDPTrackingModelDataAndForecasts.xlsx",
                            validite=3 * http.JOUR, delai=180)
    classeur = pd.ExcelFile(io.BytesIO(brut))
    a = classeur.parse("TrackingArchives")
    b = classeur.parse("TrackingDeepArchives")
    a.columns = [str(c).strip() for c in a.columns]
    b.columns = [str(c).strip() for c in b.columns]
    return a, b, classeur.parse("TrackRecord")


@lru_cache(maxsize=1)
def _gdpnow_memo():
    return _gdpnow()


def gdpnow_pib() -> pd.DataFrame:
    """Dernière prévision GDPNow avant chaque première estimation du PIB américain."""
    a, b, piste = _gdpnow_memo()
    dates = {}
    for d in (b, a):
        cible = next(c for c in d.columns if c.startswith("Publication Date of Adv"))
        for trimestre, jour in d[["Quarter being forecasted", cible]].dropna().itertuples(index=False):
            try:
                dates[pd.Period(pd.Timestamp(trimestre), "Q")] = pd.Timestamp(jour)
            except (ValueError, TypeError):
                continue
    piste = piste.iloc[:, :4]
    piste.columns = ["trimestre", "prevision", "avance", "date"]
    piste = piste[pd.to_datetime(piste["trimestre"], errors="coerce").notna()]
    piste = piste[pd.to_numeric(piste["avance"], errors="coerce").notna()]
    lignes = []
    for r in piste.itertuples(index=False):
        p = pd.Period(pd.Timestamp(r.trimestre), "Q")
        jour = dates.get(p, pd.Timestamp(r.date))
        if jour <= p.end_time:  # coquille connue du fichier : date = fin du trimestre
            continue
        lignes.append((p, _utc(jour, "08:30", "America/New_York"), float(r.avance), float(r.prevision)))
    return pd.DataFrame(lignes, columns=["periode", "publie", "valeur", "attendu"]).set_index("periode").sort_index()


def gdpnow_dates(motif: str, decalage: int, heure: str) -> pd.Series:
    """Date des grandes publications américaines, d'après le journal de GDPNow (depuis 2014)."""
    a, _, _ = _gdpnow_memo()
    d = a[["Forecast Date", "Data releases"]].dropna()
    d = d[d["Data releases"].astype(str).str.contains(motif, case=False, regex=True)]
    s = {}
    for jour in pd.to_datetime(d["Forecast Date"]):
        s.setdefault(pd.Period(jour, "M") - decalage, _utc(jour, heure, "America/New_York"))
    return _serie(s)


def cleveland_cpi() -> pd.DataFrame:
    """Prévision de la Fed de Cleveland la veille du CPI, date de sortie et chiffre (depuis 2013)."""
    brut = http.en_json("https://www.clevelandfed.org/-/media/files/webcharts/"
                        "inflationnowcasting/nowcast_month.json", validite=12 * 3600)
    lignes = []
    for bloc in brut:
        annee, mois = map(int, bloc["chart"]["subcaption"].split("-"))
        periode = pd.Period(year=annee, month=mois, freq="M")
        jours = [c["label"] for c in bloc["categories"][0]["category"] if not c.get("vline")]
        series = {s["seriesname"]: [x.get("value") for x in s["data"]] for s in bloc["dataset"]}

        def horodater(i):
            m, j = map(int, jours[i].split("/"))
            return pd.Timestamp(year=annee + (1 if m < mois else 0), month=m, day=j)
        for cle, prevu, reel in (("coeur", "Core CPI Inflation", "Actual Core CPI Inflation"),
                                 ("total", "CPI Inflation", "Actual CPI Inflation")):
            vus = [i for i, v in enumerate(series.get(reel, [])) if v not in ("", None)]
            if not vus:
                continue
            sortie = vus[0]
            avant = [i for i, v in enumerate(series[prevu]) if v not in ("", None) and i < sortie]
            if not avant:
                continue
            lignes.append((cle, periode, _utc(horodater(sortie), "08:30", "America/New_York"),
                           float(series[reel][sortie]), float(series[prevu][avant[-1]]),
                           horodater(avant[-1])))
    return pd.DataFrame(lignes, columns=["mesure", "periode", "publie", "valeur", "attendu", "date_prevision"])


def troisieme_jeudi(debut: str, fin) -> pd.Series:
    """Enquête de la Fed de Philadelphie : publiée le troisième jeudi du mois de référence."""
    s = {}
    for p in pd.period_range(debut, fin, freq="M"):
        premier = p.start_time
        jeudi = premier + pd.Timedelta(days=(3 - premier.dayofweek) % 7 + 14)
        s[p] = _utc(jeudi, "08:30", "America/New_York")
    return _serie(s)


def premier_vendredi(debut: str, fin) -> pd.Series:
    """Règle du BLS pour l'emploi : troisième vendredi après la semaine contenant le 12.

    Deux décalages constants : une semaine plus tard autour du Nouvel An, un jour plus
    tôt quand le vendredi tombe les 3 ou 4 juillet. Contrôlée sur les dates réelles
    depuis 2014, cette règle ne se trompe que lors des fermetures de l'administration.
    """
    s = {}
    for p in pd.period_range(debut, fin, freq="M"):
        douze = p.start_time + pd.Timedelta(days=11)
        samedi = douze + pd.Timedelta(days=(5 - douze.dayofweek) % 7)
        jour = samedi + pd.Timedelta(days=20)
        if p.month == 12 and jour.day <= 3:
            jour += pd.Timedelta(days=7)
        elif p.month == 6 and jour.day in (3, 4):
            jour -= pd.Timedelta(days=1)
        s[p] = _utc(jour, "08:30", "America/New_York")
    return _serie(s)


# --- Royaume-Uni ----------------------------------------------------------------
_ONS = ("https://www.ons.gov.uk/releasecalendar?keywords={mots}&release-type=type-published"
        "&limit=100&page={page}&sort=date-newest")


def _calendrier_ons(mots: str, pages: int, validite_debut: float) -> list[tuple[str, str]]:
    sorties = []
    if DEPUIS is not None:
        pages = 1
    for page in range(1, pages + 1):
        s = http.texte(_ONS.format(mots=mots.replace(" ", "%20"), page=page),
                       validite=validite_debut if page == 1 else 25 * http.JOUR, accepter_404=True)
        t = _brut(s)
        i = t.find("Add to calendar")
        t = t[i + 15:] if i >= 0 else t
        trouves = re.findall(r"(.{5,160}?) Release date: (\d{1,2} \w+ \d{4}) (\d{1,2}:\d\d\s?[ap]m) \| Published", t)
        sorties += [(a.strip(), f"{b} {c}") for a, b, c in trouves]
        if len(trouves) < 90:
            break
    return sorties


def ons(mots: str, motif: str, decalage: int, freq: str = "M", pages: int = 14) -> pd.Series:
    s = {}
    for titre, quand in _calendrier_ons(mots, pages, 12 * 3600):
        if not re.search(motif, titre, re.I):
            continue
        jour = pd.to_datetime(quand, format="%d %B %Y %I:%M%p").tz_localize("Europe/London")
        nu = jour.tz_localize(None)
        p = pd.Period(nu, "M") - decalage if freq == "M" else pd.Period(nu, "Q") - 1
        if p not in s or jour.tz_convert("UTC") < s[p]:
            s[p] = jour.tz_convert("UTC")
    return _serie(s)


def comite_boe() -> pd.Series:
    """Toutes les décisions du comité de politique monétaire : date -> taux décidé."""
    import openpyxl
    brut = http.telecharger("https://www.bankofengland.co.uk/-/media/boe/files/monetary-policy-summary-"
                            "and-minutes/mpcvoting.xlsx", validite=5 * http.JOUR)
    feuille = openpyxl.load_workbook(io.BytesIO(brut), read_only=True, data_only=True)["Bank Rate Decisions"]
    d = {pd.Timestamp(l[1]): round(100 * float(l[2]), 4) for l in feuille.iter_rows(max_col=3, values_only=True)
         if hasattr(l[1], "year") and isinstance(l[2], (int, float))}
    return pd.Series(d).sort_index()


# --- Canada ---------------------------------------------------------------------
TABLES_STATCAN = {18100004: "cpi", 14100287: "emploi", 36100434: "pib"}


@lru_cache(maxsize=1)
def statcan(debut: str = "2014-12-01") -> dict[str, pd.Series]:
    """Heure de mise en ligne des tableaux de Statistique Canada, jour par jour."""
    if DEPUIS is not None:
        debut = max(pd.Timestamp(debut), DEPUIS)
    jours = pd.bdate_range(debut, pd.Timestamp.now().normalize())

    def lire(j):
        frais = (pd.Timestamp.now() - j).days < 5
        try:
            r = http.en_json(f"https://www150.statcan.gc.ca/t1/wds/rest/getChangedCubeList/{j:%Y-%m-%d}",
                             validite=6 * 3600 if frais else http.JAMAIS)
        except http.SourceIndisponible:
            return []
        return [(TABLES_STATCAN[o["productId"]], o["releaseTime"]) for o in r.get("object", [])
                if o.get("productId") in TABLES_STATCAN]
    sorties: dict[str, dict] = {"cpi": {}, "emploi": {}, "pib": {}}
    with ThreadPoolExecutor(4) as ex:
        lots = list(ex.map(lire, jours))
    for nom, quand in sorted({x for lot in lots for x in lot}, key=lambda x: x[1]):
        t = pd.Timestamp(quand)
        if nom == "cpi":
            ok, p = 12 <= t.day <= 29, pd.Period(t, "M") - 1
        elif nom == "emploi":
            ok, p = 3 <= t.day <= 15, pd.Period(t, "M") - 1
        else:
            ok, p = True, pd.Period(t - pd.Timedelta(days=10), "M") - 2
        if ok:
            sorties[nom].setdefault(p, _utc(t, "08:30", "America/Toronto"))
    return {k: _serie(v) for k, v in sorties.items()}


# --- Australie ------------------------------------------------------------------
_ABS = "https://www.abs.gov.au/statistics/"
PAGES_ABS = {
    "cpi": "economy/price-indexes-and-inflation/consumer-price-index-australia",
    "emploi": "labour/employment-and-unemployment/labour-force-australia",
    "pib": "economy/national-accounts/australian-national-accounts-national-income-expenditure-and-product",
}


def abs_australie(nom: str) -> pd.Series:
    base = _ABS + PAGES_ABS[nom]
    index = http.texte(base, validite=12 * 3600)
    ident = PAGES_ABS[nom].rsplit("/", 1)[1]
    slugs = sorted(set(re.findall(rf"/{ident}/([a-z]{{3}}(?:-quarter)?-\d{{4}})", index)))
    s = {}

    def lire(slug):
        t = _brut(http.texte(f"{base}/{slug}", validite=http.JAMAIS, accepter_404=True))
        m = re.search(r"Release date and time (\d{2}/\d{2}/\d{4}) (\d{1,2}:\d\d[ap]m)", t)
        if not m:
            return None
        quand = pd.to_datetime(f"{m.group(1)} {m.group(2)}", format="%d/%m/%Y %I:%M%p")
        mois, annee = slug[:3], int(slug[-4:])
        p = pd.Period(year=annee, month=MOIS_EN[mois], freq="M")
        return p, quand.tz_localize("Australia/Sydney").tz_convert("UTC")
    for slug in slugs:
        if int(slug[-4:]) < premiere_annee(2000):
            continue
        r = lire(slug)
        if r:
            s[r[0]] = r[1]
    return _serie(s)


# --- Nouvelle-Zélande -----------------------------------------------------------
PAGES_NZ = {"cpi": "consumers-price-index", "emploi": "labour-market-statistics", "pib": "gross-domestic-product"}


def stats_nz(nom: str, debut: str = "2017Q3") -> pd.Series:
    s = {}
    fin = pd.Period(pd.Timestamp.now(), "Q") - 1
    for p in pd.period_range(debut, fin, freq="Q"):
        if p.year < premiere_annee(2000):
            continue
        mois = {1: "march", 2: "june", 3: "september", 4: "december"}[p.quarter]
        ancien = (pd.Period(pd.Timestamp.now(), "Q") - p).n > 2
        t = http.texte(f"https://www.stats.govt.nz/information-releases/{PAGES_NZ[nom]}-{mois}-{p.year}-quarter/",
                       validite=http.JAMAIS if ancien else 2 * http.JOUR, accepter_404=True)
        m = re.search(r"PublicationDate(?:&quot;|\")\s*:\s*(?:&quot;|\")(\d{4}-\d\d-\d\d) (\d\d:\d\d)", t)
        if m:
            s[p] = _utc(m.group(1), m.group(2), "Pacific/Auckland")
    return _serie(s)


# --- Suisse ---------------------------------------------------------------------
def ofs_ipc() -> pd.Series:
    """Embargo des communiqués de l'Office fédéral de la statistique sur l'IPC."""
    s, saut = {}, 0
    while True:
        r = http.en_json("https://dam-api.bfs.admin.ch/hub/api/dam/assets?language=de"
                         f"&title=Landesindex%20der%20Konsumentenpreise&limit=350&skip={saut}",
                         validite=12 * 3600)
        for x in r["data"]:
            titre = x["description"]["titles"]["main"]
            if x["bfs"]["articleModel"]["code"] != "MM":  # communiqués de presse seulement
                continue
            if not re.search(r"konsumentenpreis|jahresteuerung|teuerung", titre, re.I) or "harmonis" in titre.lower():
                continue
            t = pd.Timestamp(x["bfs"]["embargo"])
            local = t.tz_convert("Europe/Zurich")
            if local.day <= 20:
                p = pd.Period(local.tz_localize(None), "M") - 1
                if p not in s or t < s[p]:
                    s[p] = t
        saut += len(r["data"])
        if not r["data"] or saut >= r["total"]:
            return _serie(s)


# --- Japon ----------------------------------------------------------------------
def esri_pib() -> pd.Series:
    """Première estimation du PIB japonais (Cabinet Office, ESRI), 8 h 50 à Tokyo."""
    s = {}
    an = pd.Timestamp.now().year
    for annee in range(premiere_annee(2002), an + 1):
        u = f"https://www.esri.cao.go.jp/en/sna/data/sokuhou/files/{annee}/toukei_{annee}.html"
        t = _brut(http.texte(u, validite=http.JAMAIS if annee < an - 1 else 12 * 3600, accepter_404=True))
        for date, trim, a in re.findall(
                r"([A-Z][a-z]+\.? \d{1,2}, ?\d{4}) Quarterly Estimates of GDP ?(?:for)? ?(Jan|Apr|Jul|Oct)[^\d()]{0,16}(\d{4})"
                r"[^()]{0,30}\( ?The (?:First|1st) ?[Pp]reliminary", t):
            p = pd.Period(year=int(a), quarter={"Jan": 1, "Apr": 2, "Jul": 3, "Oct": 4}[trim], freq="Q")
            s[p] = _utc(pd.to_datetime(date.replace(".", "").replace("Sept ", "Sep ")), "08:50", "Asia/Tokyo")
    return _serie(s)


def tankan() -> pd.Series:
    """Enquête Tankan de la Banque du Japon, 8 h 50 à Tokyo."""
    s = {}
    an = pd.Timestamp.now().year
    for debut in range(2001, an + 1, 5):
        u = f"https://www.boj.or.jp/en/statistics/tk/gaiyo/{debut}/index.htm"
        t = _brut(http.texte(u, validite=http.JAMAIS if debut + 5 <= an else 12 * 3600, accepter_404=True))
        for date, mois, a in re.findall(r"([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4}) (March|June|September|December) (\d{4}) Survey", t):
            p = pd.Period(year=int(a), quarter={"March": 1, "June": 2, "September": 3, "December": 4}[mois], freq="Q")
            s[p] = _utc(pd.to_datetime(date.replace(".", "").replace("Sept", "Sep")), "08:50", "Asia/Tokyo")
    return _serie(s)
