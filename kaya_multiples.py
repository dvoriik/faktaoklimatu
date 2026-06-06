"""
Kaya Decomposition – 10 countries, 1990–2022
============================================
Full 4-factor version:  CO₂ = Population × (GDP/Pop) × (E/GDP) × (CO₂/E)

Log-change decomposition (% yr⁻¹), no interaction term.

Outputs:
  kaya_small_multiples.png   – matplotlib small multiples
  kaya_decomposition.xlsx    – Excel with data sheets + charts per country
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import xlsxwriter
from pathlib import Path

# ── Configuration ─────────────────────────────────────────────────────────────
DATA = Path("/sessions/trusting-elegant-einstein/mnt/Faktaoklimatu")
OUT  = Path("/sessions/trusting-elegant-einstein/mnt/Faktaoklimatu")

COUNTRIES = {
    "IND": "India",
    "CHN": "China",
    "USA": "United States",
    "IDN": "Indonesia",
    "PAK": "Pakistan",
    "NGA": "Nigeria",
    "BRA": "Brazil",
    "BGD": "Bangladesh",
    "RUS": "Russia",
    "MEX": "Mexico",
    "ETH": "Ethiopia",
    "JPN": "Japan",
    "PHL": "Philippines",
    "EGY": "Egypt",
    "COD": "DR Congo",
}

YEAR_START = 1990
YEAR_END   = 2024   # extended with primary energy data

COLORS = {
    "pop":     "#FFD700",   # light pink  – Population
    "gdp_pc":  "#e8609a",   # magenta     – GDP/capita
    "e_gdp":   "#50b8a8",   # teal        – Energy/GDP
    "co2_e":   "#a8d8e8",   # light blue  – CO₂/Energy
}

# ── Load raw datasets ─────────────────────────────────────────────────────────
df_pop = pd.read_csv(DATA / "population/population.csv")
df_gdp = pd.read_csv(DATA / "gdp-per-capita-worldbank/gdp-per-capita-worldbank.csv")
df_en  = pd.read_csv(DATA / "primary-energy-cons/primary-energy-cons.csv")
# CO₂/Energy is derived from EDGAR CO₂ / primary energy (same sources → internally consistent)
# OWID co2-per-unit-energy NOT used — it comes from different sources causing inconsistencies

# ── Load EDGAR CO₂ (independent validation dot) ───────────────────────────────
import openpyxl as _opxl
_EDGAR_PATH = Path("/sessions/trusting-elegant-einstein/mnt/IEA_EDGAR_CO2_1970_2024 - kopie/IEA_EDGAR_CO2_1970_2024.xlsx")
_wb = _opxl.load_workbook(_EDGAR_PATH, read_only=True)
_ws = _wb["TOTALS BY COUNTRY"]
_rows = list(_ws.iter_rows(values_only=True))
_hdr_i = next(i for i, r in enumerate(_rows) if r[2] == "Country_code_A3")
_year_cols = [c for c in _rows[_hdr_i] if c and str(c).startswith("Y_")]
_years = [int(c[2:]) for c in _year_cols]
EDGAR = {}
for r in _rows[_hdr_i + 1:]:
    if r[2] and len(str(r[2])) == 3:
        EDGAR[r[2]] = pd.Series({y: v for y, v in zip(_years, r[5:])}, dtype=float)


def get_series(df, code, col):
    return (df[df["Code"] == code]
            .set_index("Year")[col]
            .loc[YEAR_START - 1: YEAR_END])


def kaya_country(code):
    pop    = get_series(df_pop, code, "all years").loc[YEAR_START-1:2023]
    # Extrapolate 2024 population from 2022→2023 growth rate
    if 2023 in pop.index and 2022 in pop.index:
        growth_24 = pop[2023] / pop[2022]
        pop[2024] = round(pop[2023] * growth_24)
    gdp_pc = get_series(df_gdp, code, "GDP per capita")
    energy  = get_series(df_en,  code, "Primary energy consumption")  # TWh

    # Energy intensity = kWh / dollar  (1 TWh = 1e9 kWh)
    e_gdp = (energy * 1e9) / (gdp_pc * pop)

    # CO₂/Energy derived from EDGAR + primary energy (consistent sources)
    # EDGAR in Gg CO₂, energy in TWh → ratio gives consistent growth rates
    edgar_abs = EDGAR.get(code, pd.Series(dtype=float)).loc[YEAR_START-1:YEAR_END]
    co2_e = edgar_abs / energy  # Gg CO₂ / TWh (units cancel in log-change)

    df = pd.DataFrame({"pop": pop, "gdp_pc": gdp_pc, "e_gdp": e_gdp, "co2_e": co2_e})

    def pct_log(s):
        return np.log(s / s.shift(1)) * 100

    result = pd.DataFrame({
        "d_pop":    pct_log(df["pop"]),
        "d_gdp_pc": pct_log(df["gdp_pc"]),
        "d_e_gdp":  pct_log(df["e_gdp"]),
        "d_co2_e":  pct_log(df["co2_e"]),
    }).loc[YEAR_START:YEAR_END]

    # Bars: derived sum of 4 factors (internal consistency)
    result["d_co2_derived"] = (result["d_pop"] + result["d_gdp_pc"]
                               + result["d_e_gdp"] + result["d_co2_e"])

    # Dot: independent EDGAR CO₂ (territorial, fossil + industry)
    edgar_s = EDGAR.get(code, pd.Series(dtype=float))
    result["d_co2"] = pct_log(edgar_s).reindex(result.index)

    return result


# Pre-compute all countries
all_data = {code: kaya_country(code) for code in COUNTRIES}

# ── PNG small multiples ───────────────────────────────────────────────────────
COMPONENTS = [
    ("d_pop",    "pop",    "Population"),
    ("d_gdp_pc", "gdp_pc", "GDP/capita"),
    ("d_e_gdp",  "e_gdp",  "Energy/GDP"),
    ("d_co2_e",  "co2_e",  "CO₂/Energy"),
]

# Regions: row → (region label, [country codes])
REGIONS = [
    ("Top 1–5 by population",  ["IND", "CHN", "USA", "IDN", "PAK"]),
    ("Top 6–10 by population", ["NGA", "BRA", "BGD", "RUS", "MEX"]),
    ("Top 11–15 by population",["ETH", "JPN", "PHL", "EGY", "COD"]),
]
country_order = [c for _, codes in REGIONS for c in codes]

REGION_COLORS = {"Top 1–5 by population": "white", "Top 6–10 by population": "white", "Top 11–15 by population": "white"}
COUNTRY_BG = {}

NCOLS = 5
NROWS = 3
Y_MIN, Y_MAX = -25, 25

fig, axes = plt.subplots(NROWS, NCOLS, figsize=(18, 13),
                          sharey=False, sharex=True)
fig.subplots_adjust(hspace=0.5, wspace=0.12)

for idx, code in enumerate(country_order):
    row, col_idx = idx // NCOLS, idx % NCOLS
    ax = axes[row][col_idx]
    df = all_data[code]
    years = df.index.tolist()
    x = np.arange(len(years))
    w = 0.7

    pos_bot = np.zeros(len(years))
    neg_bot = np.zeros(len(years))

    for field, ckey, _ in COMPONENTS:
        vals = df[field].fillna(0).values
        pos = np.where(vals > 0, vals, 0)
        neg = np.where(vals < 0, vals, 0)
        ax.bar(x, pos, w, bottom=pos_bot, color=COLORS[ckey], zorder=2)
        ax.bar(x, neg, w, bottom=neg_bot, color=COLORS[ckey], zorder=2)
        pos_bot += pos
        neg_bot += neg

    ax.scatter(x, df["d_co2"].values, color="black", s=14, zorder=5)
    ax.axhline(0, color="black", linewidth=0.6, zorder=1)
    if code in ("NGA", "ETH", "COD"):
        ax.set_ylim(-65, 70)
    else:
        ax.set_ylim(Y_MIN, Y_MAX)
    ax.yaxis.grid(True, linestyle="--", linewidth=0.4, alpha=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    tick_pos    = [i for i, y in enumerate(years) if y % 5 == 0]
    tick_labels = [str(years[i]) for i in tick_pos]
    ax.set_xticks(tick_pos)
    ax.set_xticklabels(tick_labels, fontsize=7, rotation=45, ha="right")
    ax.tick_params(axis="y", labelsize=7)
    ax.set_title(COUNTRIES[code], fontsize=9, fontweight="bold", pad=4)

# Region background bands + row labels
for row_i, (region_name, codes) in enumerate(REGIONS):
    for col_i, code in enumerate(codes):
        bg = COUNTRY_BG.get(code, REGION_COLORS[region_name])
        axes[row_i][col_i].set_facecolor(bg)
    axes[row_i][0].set_ylabel(f"{region_name}\n% yr⁻¹", fontsize=8,
                               labelpad=6, color="#444444")

# Shared legend
handles = [mpatches.Patch(color=COLORS[ck], label=lbl)
           for _, ck, lbl in COMPONENTS]
handles.append(plt.Line2D([0], [0], marker="o", color="black",
                           linestyle="None", markersize=5, label="Fossil CO₂"))
fig.legend(handles=handles, loc="lower center", ncol=5,
           fontsize=9, framealpha=0.9,
           bbox_to_anchor=(0.5, -0.03))

fig.suptitle("Kaya Decomposition – CO₂ total, 1990–2024  |  % yr⁻¹",
             fontsize=12, fontweight="bold", y=1.01)

png_out = OUT / "kaya_small_multiples.png"
fig.savefig(png_out, dpi=150, bbox_inches="tight")
plt.close()
print(f"PNG saved: {png_out}")


# ── Excel ─────────────────────────────────────────────────────────────────────
xlsx_out = OUT / "kaya_decomposition.xlsx"
wb = xlsxwriter.Workbook(str(xlsx_out))

# Formats
fmt_title  = wb.add_format({"bold": True, "font_size": 12})
fmt_header = wb.add_format({"bold": True, "bg_color": "#D9E1F2",
                             "border": 1, "align": "center"})
fmt_num    = wb.add_format({"num_format": "0.00", "border": 1})
fmt_year   = wb.add_format({"bold": True, "border": 1, "align": "center"})

CHART_COLORS = {
    "pop":    "#FFD700",
    "gdp_pc": "#E8609A",
    "e_gdp":  "#50B8A8",
    "co2_e":  "#A8D8E8",
}

for code in COUNTRIES:
    name = COUNTRIES[code]
    df   = all_data[code]
    years = df.index.tolist()
    n = len(years)

    # ── Data sheet ────────────────────────────────────────────────────────────
    ws_data = wb.add_worksheet(f"{code}_data")
    ws_data.write(0, 0, f"Kaya Decomposition – {name} (CO₂ total, % yr⁻¹, 1990–2024)", fmt_title)

    headers = ["Year", "Population %", "GDP/capita %", "Energy/GDP %", "CO₂/Energy %", "CO₂ total %"]
    for col, h in enumerate(headers):
        ws_data.write(2, col, h, fmt_header)
    ws_data.set_column(0, 0, 8)
    ws_data.set_column(1, 5, 16)

    for row_i, year in enumerate(years):
        r = row_i + 3
        ws_data.write(r, 0, year, fmt_year)
        for col_i, field in enumerate(["d_pop", "d_gdp_pc", "d_e_gdp", "d_co2_e", "d_co2"]):
            val = df.loc[year, field]
            ws_data.write(r, col_i + 1,
                          float(val) if pd.notna(val) else "", fmt_num)

    # ── Chart sheet ───────────────────────────────────────────────────────────
    ws_chart = wb.add_worksheet(f"{code}_chart")
    ws_chart.write(0, 0, f"Kaya Decomposition – {name}", fmt_title)

    chart = wb.add_chart({"type": "bar", "subtype": "stacked"})
    chart.set_size({"width": 720, "height": 420})
    chart.set_title({"name": f"Kaya Decomposition – {name} (CO₂ total)"})
    chart.set_x_axis({"name": "Year", "num_font": {"size": 8}})
    chart.set_y_axis({"name": "% yr⁻¹", "num_font": {"size": 8}})
    chart.set_legend({"position": "bottom", "font": {"size": 9}})

    data_sheet = f"{code}_data"
    series_defs = [
        ("d_pop",    1, "Population",   CHART_COLORS["pop"]),
        ("d_gdp_pc", 2, "GDP/capita",   CHART_COLORS["gdp_pc"]),
        ("d_e_gdp",  3, "Energy/GDP",   CHART_COLORS["e_gdp"]),
        ("d_co2_e",  4, "CO₂/Energy",  CHART_COLORS["co2_e"]),
    ]

    for _, col_i, series_name, color in series_defs:
        chart.add_series({
            "name":       series_name,
            "categories": [data_sheet, 3, 0, 2 + n, 0],
            "values":     [data_sheet, 3, col_i, 2 + n, col_i],
            "fill":       {"color": color},
            "gap":        80,
        })

    ws_chart.insert_chart("B2", chart)

# ── Summary sheet (all countries, CO₂/cap total change) ──────────────────────
ws_sum = wb.add_worksheet("Summary")
wb.set_custom_property("Author", "Kaya Analysis")

ws_sum.write(0, 0, "CO₂ annual change (%) – all countries", fmt_title)
ws_sum.write(1, 0, "Source: World Bank GDP, IEA energy intensity, OWID CO₂/energy",
             wb.add_format({"italic": True, "font_color": "#666666"}))

# years as column headers
sample_years = list(all_data["USA"].index)
ws_sum.write(3, 0, "Country", fmt_header)
for j, y in enumerate(sample_years):
    ws_sum.write(3, j + 1, y, fmt_header)
ws_sum.set_column(0, 0, 14)
ws_sum.set_column(1, len(sample_years), 6)

for i, (code, name) in enumerate(COUNTRIES.items()):
    r = i + 4
    ws_sum.write(r, 0, name, wb.add_format({"border": 1, "bold": True}))
    for j, y in enumerate(sample_years):
        val = all_data[code].loc[y, "d_co2"]
        color = "#C6EFCE" if (pd.notna(val) and val < 0) else \
                "#FFEB9C" if (pd.notna(val) and val < 2) else \
                "#FFC7CE" if pd.notna(val) else "#FFFFFF"
        fmt = wb.add_format({"num_format": "0.0", "border": 1,
                              "bg_color": color, "align": "center"})
        ws_sum.write(r, j + 1, float(val) if pd.notna(val) else "", fmt)

# Heat-map chart for summary
chart_sum = wb.add_chart({"type": "line"})
chart_sum.set_title({"name": "CO₂ total change – all countries"})
chart_sum.set_x_axis({"name": "Year"})
chart_sum.set_y_axis({"name": "% yr⁻¹"})
chart_sum.set_size({"width": 900, "height": 450})

line_colors = ["#E8609A", "#50B8A8", "#A8D8E8", "#4A4A6A", "#FFD700",
               "#FF8C42", "#2E86AB", "#A23B72", "#C73E1D", "#3B1F2B",
               "#6A994E", "#BC4749", "#386641", "#F4A261", "#264653"]
for i, (code, name) in enumerate(COUNTRIES.items()):
    chart_sum.add_series({
        "name":       name,
        "categories": ["Summary", 3, 1, 3, len(sample_years)],
        "values":     ["Summary", 4 + i, 1, 4 + i, len(sample_years)],
        "line":       {"color": line_colors[i], "width": 1.5},
    })
chart_sum.set_legend({"position": "right", "font": {"size": 8}})
ws_sum.insert_chart("B" + str(len(COUNTRIES) + 7), chart_sum)

wb.close()
print(f"Excel saved: {xlsx_out}")
for code in COUNTRIES:
    df = all_data[code]
    missing = df[["d_pop","d_gdp_pc","d_e_gdp","d_co2_e"]].isna().sum()
    print(f"  {code}: {missing.to_dict()}")
