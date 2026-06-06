# Metodika: Kaya decomposition

## Postup

Analýza využívá **Kaya identity** (Kaya & Yokobori, 1997), která rozkládá meziroční změnu emisí CO₂ ze spalování fosilních paliv na čtyři multiplikativní faktory: změnu počtu obyvatel, změnu HDP na obyvatele, změnu energetické intenzity ekonomiky (spotřeba primární energie na jednotku HDP) a změnu emisní intenzity energetického mixu (CO₂ na jednotku energie). Pro každý rok *t* a každý stát je aplikován logaritmický rozklad:

> Δln(CO₂) = Δln(Population) + Δln(GDP/capita) + Δln(Energy/GDP) + Δln(CO₂/Energy)

kde každý člen představuje přibližnou procentuální meziroční změnu daného faktoru (% yr⁻¹). Logaritmický rozklad je exaktní aditivní dekompozicí bez zbytku — podmínkou je konzistentní použití stejných zdrojových dat. Energetická intenzita **není** přebírána z předem spočítaného datasetu, ale odvozena přímo jako podíl primární spotřeby energie (TWh) a celkového HDP (GDP/capita × Population), čímž je zajištěna konzistence se zbývajícími faktory. Populace pro rok 2024 je extrapolována lineárním trendem z let 2022–2023. Výpočty jsou provedeny v Pythonu (pandas, numpy, matplotlib, xlsxwriter); kód je součástí technické přílohy.

## Zdroje dat

| Proměnná | Zdroj | Dostupnost | Odkaz |
|---|---|---|---|
| HDP na obyvatele (PPP, stálé ceny 2017) | Eurostat, OECD, IMF, World Bank — zpracováno Our World in Data | 1990–2024 | [ourworldindata.org](https://ourworldindata.org/grapher/gdp-per-capita-worldbank?v=1&csvType=full&useColumnShortNames=false) |
| Počet obyvatel | OSN, World Population Prospects 2024 — zpracováno Our World in Data | 1950–2023 | [ourworldindata.org](https://ourworldindata.org/explorers/population-and-demography?indicator=Population&Sex=Both+sexes&Age=Total&Projection+scenario=None) |
| Primární spotřeba energie | U.S. EIA (2026); Energy Institute – Statistical Review of World Energy (2025) — zpracováno Our World in Data | 1965–2024 | [ourworldindata.org](https://ourworldindata.org/grapher/primary-energy-cons?v=1&csvType=full&useColumnShortNames=false) |
| CO₂ na jednotku energie | Global Carbon Budget (2025); U.S. EIA (2026); Energy Institute (2025) — zpracováno Our World in Data | 1965–2024 | [ourworldindata.org](https://ourworldindata.org/grapher/co2-per-unit-energy?v=1&csvType=full&useColumnShortNames=false) |

Analýza zahrnuje 15 nejlidnatějších států světa (počet obyvatel > 100 mil. v roce 2022) za období 1990–2024. Populace pro rok 2024 je extrapolována lineárním trendem z let 2022–2023 (změna < 2 % ročně u všech zemí). Jako nezávislá validace slouží data EDGAR (IEA-EDGAR CO₂ v2025, JRC): tečka v grafu zobrazuje skutečnou meziroční změnu emisí z EDGAR, zatímco sloupce vycházejí z výše popsaného rozkladu. Srovnání pro USA (1991–2022) ukazuje průměrnou odchylku **0,65 p.p.** a maximální odchylku **3,6 p.p.** (rok 1997 a 2002), kde rozdíl pramení z odlišné metodiky reportování energetiky mezi EDGAR/JRC a EIA/Energy Institute.

## Zdroj pro validaci

| Proměnná | Zdroj | Odkaz |
|---|---|---|
| Celkové emise CO₂ (tečka v grafu) | IEA-EDGAR CO₂ v2025, Joint Research Centre (JRC) | [edgar.jrc.ec.europa.eu](https://edgar.jrc.ec.europa.eu/dataset_ghg2025) |
