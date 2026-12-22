# Sources des données et droits

Les données ne sont pas couvertes par la licence MIT du code : elles appartiennent aux organismes ci-dessous.
Conditions lues en décembre 2026. Ce relevé n'est pas un avis juridique.

*Data is not covered by the MIT licence. It belongs to the providers listed below, under the linked terms.*

## Dans le dépôt (`donnees/livrees/`)

Seulement des séries dont **toutes** les sources, dates comprises, autorisent la republication en citant la source.
Rémanence les a modifiées : sélection, conversion d'unités, calcul de variations, dates mises en temps universel.
Les surprises et les valeurs attendues sont des calculs de Rémanence. Aucun organisme ne les approuve ni n'en répond.

| Organisme | Utilisé pour | Conditions officielles | Mention |
|---|---|---|---|
| Réserve fédérale (Board of Governors) | changes H.10, taux à 2 ans H.15, dates des réunions | [domaine public, source à citer](https://www.federalreserve.gov/disclaimer.htm) | Source: Board of Governors of the Federal Reserve System. |
| Banque centrale européenne | fixing de 14 h 15, courbe des taux AAA, taux de dépôt, dates des réunions | [réutilisation libre, source à citer, modifications à signaler](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html) | Source : Banque centrale européenne. Cours convertis en dollars par unité de devise. |
| Eurostat | chiffres et dates de la zone euro | [CC BY 4.0](https://ec.europa.eu/eurostat/help/copyright-notice) | Source : Eurostat, communiqués Euro-indicateurs et jeu prc_hicp_minr. Données retraitées, Eurostat n'en est pas responsable. |
| Office for National Statistics | inflation, chômage et dates britanniques | [Open Government Licence v3.0](https://www.ons.gov.uk/help/terms-conditions) | Source: Office for National Statistics licensed under the Open Government Licence v3.0. |
| OCDE | premières publications de sept pays, indices de prix | [réutilisation libre, source à citer, droits de tiers réservés](https://www.oecd.org/en/about/terms-conditions.html) | OECD (2026), Short-term economic statistics revisions and Consumer price indices (COICOP 2018), https://sdmx.oecd.org (accessed on 22 December 2026). Adapted. |
| Banque des règlements internationaux | taux directeurs | [réutilisation libre, BRI et banque centrale à citer, sans supplément de prix dans un produit payant](https://data.bis.org/help/legal) | Source: BIS, Central bank policy rates (no endorsement by the BIS); national sources: Federal Reserve, ECB, Bank of England, Bank of Japan, Swiss National Bank, Bank of Canada, Reserve Bank of Australia, Reserve Bank of New Zealand. |
| Ministère des Finances du Japon | taux à 2 ans | [Public Data License 1.0, compatible CC BY 4.0](https://www.mof.go.jp/english/about_mof/notice/index.html) | Created by editing Interest Rate (Ministry of Finance, Japan). |
| Reserve Bank of Australia | taux à 2 ans, taux directeur et dates | [réutilisation libre, source à citer](https://www.rba.gov.au/copyright/) | Source: Reserve Bank of Australia 2026. |
| Statistique Canada | dates de publication | [Licence ouverte de Statistique Canada](https://www.statcan.gc.ca/en/terms-conditions/open-licence) | Adapted from Statistics Canada, release times of tables 18-10-0004, 14-10-0287 and 36-10-0434, December 2026. This does not constitute an endorsement by Statistics Canada of this product. |
| Australian Bureau of Statistics | dates de publication | [CC BY 4.0](https://www.abs.gov.au/website-privacy-copyright-and-disclaimer) | Based on Australian Bureau of Statistics data. |
| Stats NZ | dates de publication | [CC BY 4.0](https://www.stats.govt.nz/about-us/copyright/) | This work includes Stats NZ's data which are licensed by Stats NZ for reuse under the Creative Commons Attribution 4.0 International licence. |
| Office fédéral de la statistique (Suisse) | dates de publication | [utilisation libre, source obligatoire](https://www.bfs.admin.ch/de/nutzungsbedingungen) | Source : Office fédéral de la statistique (OFS), indice suisse des prix à la consommation. |
| Cabinet Office du Japon (ESRI) | dates de publication | [réutilisation libre, compatible CC BY 4.0](https://www.cao.go.jp/en/notice-e.html) | Created by editing Quarterly Estimates of GDP (ESRI, Cabinet Office, Japan). |

Séries : `changes_h10`, `changes_bce`, `taux_directeurs`, `2a_USD`, `2a_EUR`, `2a_JPY`, `2a_AUD`, `USD.taux`, `EUR.cpi`, `EUR.chomage`, `EUR.pib`, `EUR.production`, `EUR.ventes`, `EUR.taux`, `GBP.cpi`, `GBP.chomage`, `GBP.pib`, `JPY.cpi`, `JPY.chomage`, `JPY.pib`, `CHF.cpi`, `CHF.pib`, `CAD.cpi`, `CAD.chomage`, `CAD.pib`, `AUD.cpi`, `AUD.chomage`, `AUD.pib`, `AUD.taux`, `NZD.cpi`, `NZD.chomage`, `NZD.pib`, `NZD.taux`.

## Téléchargées par l'application au premier lancement, jamais dans le dépôt

La republication est interdite, limitée à un usage non commercial, ou pas clairement autorisée. L'application va les
chercher chez l'organisme et les garde sur ton ordinateur (`donnees/instantane/` et `application/donnees/`, exclus de
git). Ne les republie pas.

| Organisme | Utilisé pour | Conditions officielles | Mention |
|---|---|---|---|
| Fed de Philadelphie | emploi, production, inflation avant 2013, enquête industrielle | [information, éducation et recherche seulement ; republication non prévue](https://www.philadelphiafed.org/about-us/privacy-notice) | Source: Federal Reserve Bank of Philadelphia. |
| Fed de Cleveland | inflation américaine et sa prévision | [usage non commercial, personnel ou éducatif](https://www.clevelandfed.org/privacy) | Source: Federal Reserve Bank of Cleveland, Inflation Nowcasting. |
| Fed d'Atlanta (GDPNow) | PIB américain, sa prévision, dates américaines | [usage personnel et éducatif seulement](https://www.atlantafed.org/research-and-data/data/gdpnow) | Source: Federal Reserve Bank of Atlanta, GDPNow. |
| Banque d'Angleterre | taux à 2 ans, votes du comité | [usage personnel ou interne, sinon accord écrit](https://www.bankofengland.co.uk/legal) | Source: Bank of England. |
| Banque du Canada (CanDeal) | taux à 2 ans | [propriété de CanDeal, redistribution interdite](https://www.bankofcanada.ca/valet/observations/BD.CDN.2YR.DQ.YLD/json?recent=1) | Source: Bank of Canada, CanDeal Data and Analytics. |
| Banque nationale suisse | taux à 2 ans, dates des décisions | [usage non commercial seulement](https://www.snb.ch/en/srv/disclaimer_copyright) | Source: Swiss National Bank. |
| Banque du Japon | dates des décisions et du Tankan | [copie non commerciale seulement, sans modification](https://www.boj.or.jp/en/copyright.htm) | Source: Bank of Japan. |
| Enquêtes de confiance reprises par l'OCDE | confiance des ménages, climat des affaires | [les instituts d'origine, parfois privés, gardent leurs droits](https://www.oecd.org/en/about/terms-conditions.html) | Source: OECD, business tendency and consumer opinion surveys. |

Séries : `2a_GBP`, `2a_CHF`, `2a_CAD`, `USD.cpi`, `USD.nfp`, `USD.chomage`, `USD.pib`, `USD.production`, `USD.philly`, `EUR.confiance`, `GBP.confiance`, `GBP.taux`, `JPY.tankan`, `JPY.taux`, `CHF.kof`, `CHF.taux`, `CAD.affaires`, `CAD.taux`, `AUD.confiance`, `NZD.affaires`.

Une série est écartée en entier dès qu'une seule de ses sources n'est pas librement republiable. Exemple : le chômage
américain vient de l'OCDE, mais ses dates viennent de la Fed d'Atlanta.
