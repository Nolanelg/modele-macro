"""Prix quotidiens : changes (Fed H.10, BCE) et taux d'État à 2 et 10 ans.

Chaque série porte l'heure à laquelle son prix est relevé. C'est cette heure, et
non la seule date, qui décide si un prix contient déjà une annonce.
"""
from __future__ import annotations

import io
import re
import zipfile

import pandas as pd

from . import http

# (heure locale du relevé, fuseau) pour chaque famille de prix.
HEURES_RELEVE = {
    "fx_h10": ("12:00", "America/New_York"),   # taux acheteurs de midi, New York
    "fx_bce": ("14:15", "Europe/Berlin"),      # concertation quotidienne de la BCE
    "2a_USD": ("15:30", "America/New_York"),   # courbe du Trésor, fin de séance
    "2a_EUR": ("17:15", "Europe/Berlin"),      # courbe AAA de la BCE, clôture
    "2a_GBP": ("16:15", "Europe/London"),      # courbe de la Banque d'Angleterre, clôture
    "2a_JPY": ("15:00", "Asia/Tokyo"),         # ministère des Finances, clôture
    "2a_CHF": ("17:00", "Europe/Zurich"),      # BNS, clôture
    "2a_CAD": ("16:30", "America/Toronto"),    # Banque du Canada, clôture
    "2a_AUD": ("16:30", "Australia/Sydney"),   # RBA, clôture
}

H10 = ("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H10"
       "&series=60f32914ab61dfab590e0e470153e3ae&lastobs=&from=01/01/1999&to=12/31/2099"
       "&filetype=csv&label=include&layout=seriescolumn")
# code Fed -> (devise, True si la cotation est « dollars par unité de devise »)
CODES_H10 = {
    "RXI$US_N.B.EU": ("EUR", True), "RXI$US_N.B.UK": ("GBP", True),
    "RXI$US_N.B.AL": ("AUD", True), "RXI$US_N.B.NZ": ("NZD", True),
    "RXI_N.B.JA": ("JPY", False), "RXI_N.B.SZ": ("CHF", False),
    "RXI_N.B.CA": ("CAD", False),
}
H15 = ("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H15"
       "&series=bf17364827e38702b42a58cf8eaa3f78&lastobs=&from=01/01/1999&to=12/31/2099"
       "&filetype=csv&label=include&layout=seriescolumn")


def _csv_fed(url: str) -> pd.DataFrame:
    brut = http.texte(url, validite=12 * 3600)
    lignes = brut.splitlines()
    debut = next(i for i, l in enumerate(lignes) if l.startswith('"Time Period"'))
    d = pd.read_csv(io.StringIO("\n".join(lignes[debut:])), na_values=["ND", "NC", "NA", ""])
    d = d.rename(columns={"Time Period": "date"})
    d["date"] = pd.to_datetime(d["date"])
    return d.set_index("date").apply(pd.to_numeric, errors="coerce")


def changes_h10() -> pd.DataFrame:
    """Valeur d'une unité de chaque devise en dollars, relevée à midi à New York."""
    d = _csv_fed(H10)
    s = {dev: (d[c] if direct else 1.0 / d[c]) for c, (dev, direct) in CODES_H10.items()}
    return pd.DataFrame(s).dropna(how="all").sort_index()


def changes_bce() -> pd.DataFrame:
    """Même convention (dollars par unité), d'après le fixing BCE de 14 h 15."""
    z = zipfile.ZipFile(io.BytesIO(http.telecharger(
        "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip", validite=6 * 3600)))
    d = pd.read_csv(z.open(z.namelist()[0]), na_values=["N/A"])
    d["Date"] = pd.to_datetime(d["Date"])
    d = d.set_index("Date").sort_index()
    usd = d["USD"]  # dollars pour un euro
    s = {"EUR": usd}
    for dev in ("GBP", "JPY", "CHF", "CAD", "AUD", "NZD"):
        s[dev] = usd / d[dev]
    return pd.DataFrame(s).dropna(how="all")


def _taux_usd() -> pd.DataFrame:
    d = _csv_fed(H15)
    return d.rename(columns={"RIFLGFCY02_N.B": "2a", "RIFLGFCY10_N.B": "10a"})[["2a", "10a"]]


def _taux_eur() -> pd.DataFrame:
    s = {}
    for nom, cle in (("2a", "SR_2Y"), ("10a", "SR_10Y")):
        brut = http.texte("https://data-api.ecb.europa.eu/service/data/YC/"
                          f"B.U2.EUR.4F.G_N_A.SV_C_YM.{cle}?format=csvdata&detail=dataonly",
                          validite=12 * 3600, delai=120)
        d = pd.read_csv(io.StringIO(brut))
        s[nom] = pd.Series(d["OBS_VALUE"].values, index=pd.to_datetime(d["TIME_PERIOD"]))
    return pd.DataFrame(s)


def _taux_gbp() -> pd.DataFrame:
    import openpyxl
    base = "https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/"
    morceaux = []
    for fichier, validite in (("glcnominalddata.zip", 20 * http.JOUR),
                              ("latest-yield-curve-data.zip", 12 * 3600)):
        z = zipfile.ZipFile(io.BytesIO(http.telecharger(base + fichier, validite=validite, delai=240)))
        for nom in z.namelist():
            if fichier.startswith("glc"):
                annee = re.search(r"_(\d{4})", nom)
                if not annee or int(annee.group(1)) < 2005:
                    continue
            elif "GLC Nominal daily" not in nom:
                continue
            wb = openpyxl.load_workbook(io.BytesIO(z.read(nom)), read_only=True, data_only=True)
            feuille = next(n for n in wb.sheetnames if re.search(r"spot curve", n, re.I)
                           and not re.search(r"short", n, re.I))
            ech = None
            for ligne in wb[feuille].iter_rows(values_only=True):
                if ech is None:
                    nombres = [(i, v) for i, v in enumerate(ligne) if isinstance(v, (int, float))]
                    if len(nombres) > 20:
                        ech = {round(float(v), 2): i for i, v in nombres}
                    continue
                if hasattr(ligne[0], "year"):
                    morceaux.append((pd.Timestamp(ligne[0]), ligne[ech[2.0]], ligne[ech[10.0]]))
    d = pd.DataFrame(morceaux, columns=["date", "2a", "10a"]).drop_duplicates("date", keep="last")
    return d.set_index("date").apply(pd.to_numeric, errors="coerce").sort_index()


def _taux_jpy() -> pd.DataFrame:
    base = "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
    morceaux = []
    for url, validite in ((base + "historical/jgbcme_all.csv", 5 * http.JOUR),
                          (base + "jgbcme.csv", 12 * 3600)):
        d = pd.read_csv(io.StringIO(http.texte(url, validite=validite)), skiprows=1, na_values=["-"])
        d = d[d["Date"].astype(str).str.match(r"^\d{4}/")]
        morceaux.append(pd.DataFrame({"2a": pd.to_numeric(d["2Y"].values, errors="coerce"),
                                      "10a": pd.to_numeric(d["10Y"].values, errors="coerce")},
                                     index=pd.to_datetime(d["Date"].values)))
    d = pd.concat(morceaux)
    return d[~d.index.duplicated(keep="last")].sort_index()


def _taux_chf() -> pd.DataFrame:
    brut = http.texte("https://data.snb.ch/api/cube/rendoblid/data/csv/en", codage="utf-8-sig",
                      validite=5 * http.JOUR)
    d = pd.read_csv(io.StringIO(brut), sep=";", skiprows=3)
    d["Date"] = pd.to_datetime(d["Date"])
    p = d[d["D0"].isin(["2J", "10J"])].pivot(index="Date", columns="D0", values="Value")
    return p.rename(columns={"2J": "2a", "10J": "10a"}).apply(pd.to_numeric, errors="coerce")


def _taux_cad() -> pd.DataFrame:
    s = {}
    for nom, cle in (("2a", "BD.CDN.2YR.DQ.YLD"), ("10a", "BD.CDN.10YR.DQ.YLD")):
        obs = http.en_json(f"https://www.bankofcanada.ca/valet/observations/{cle}/json"
                           "?start_date=2001-01-01", validite=12 * 3600)["observations"]
        s[nom] = pd.Series({pd.Timestamp(o["d"]): float(o[cle]["v"]) for o in obs if o.get(cle, {}).get("v")})
    return pd.DataFrame(s)


def _taux_aud() -> pd.DataFrame:
    brut = http.texte("https://www.rba.gov.au/statistics/tables/csv/f2-data.csv",
                      codage="utf-8-sig", validite=12 * 3600)
    lignes = brut.splitlines()
    codes = next(l for l in lignes if l.startswith("Series ID")).split(",")
    d = pd.read_csv(io.StringIO("\n".join(l for l in lignes if re.match(r"^\d{2}-\w{3}-\d{4}", l))),
                    header=None, names=codes)
    d.index = pd.to_datetime(d["Series ID"], format="%d-%b-%Y")
    recent = d.rename(columns={"FCMYGBAG2D": "2a", "FCMYGBAG10D": "10a"})[["2a", "10a"]]
    return recent.apply(pd.to_numeric, errors="coerce")


TAUX = {"USD": _taux_usd, "EUR": _taux_eur, "GBP": _taux_gbp, "JPY": _taux_jpy,
        "CHF": _taux_chf, "CAD": _taux_cad, "AUD": _taux_aud}

ZONES_BRI = {"US": "USD", "XM": "EUR", "GB": "GBP", "JP": "JPY",
             "CH": "CHF", "CA": "CAD", "AU": "AUD", "NZ": "NZD"}


def taux_directeurs() -> pd.DataFrame:
    """Taux directeurs quotidiens (Banque des règlements internationaux)."""
    brut = http.texte("https://stats.bis.org/api/v1/data/WS_CBPOL/D." + "+".join(ZONES_BRI)
                      + "/all?format=csv&startPeriod=1999-01-01&detail=dataonly",
                      validite=12 * 3600, delai=180)
    d = pd.read_csv(io.StringIO(brut))
    d = d.assign(devise=d["REF_AREA"].map(ZONES_BRI), date=pd.to_datetime(d["TIME_PERIOD"]))
    return d.pivot_table(index="date", columns="devise", values="OBS_VALUE").sort_index().ffill()
