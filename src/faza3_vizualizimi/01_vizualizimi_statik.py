"""Hapi 1 (faza 3): vizualizimi statik sipas tipeve të të dhënave.

Rregulli: tipi i të dhënës vendos llojin e grafikut.
  Tipi i të dhënës                        Grafiku                         Figura
  1. Numerike kontinuale (ratio)          histogram (boshti x në log)     01_1
  2. Numerike sipas grupeve               boxplot                         01_2
  3. Nominale (vendet)                    shtylla horizontale të renditura 01_3
  4. Nominale + pjesa kumulative          diagrami Pareto                 01_4
  5. Ordinale (kategoria e vlerës)        shtylla në rendin natyral       01_5
  6. Kohore (muaji)                       vijë                            01_6
  7. Hierarkike (seksioni HS)             treemap                         01_7
  8. Relacionale (dy numerike)            hexbin (dendësia e pikave)      01_8
  9. Dy kategorike (seksion × muaj)       heatmap                         01_9
 10. Binare (anomali po/jo)               shtylla të krahasuara           01_10

Hyrja:  data/processed/faza2/importet_per_vizualizim_f2.csv
Daljet: reports/faza3/statik/01_*.png
"""
import inspect
import sys
import textwrap
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import squarify

matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.faza3_vizualizimi.stili import (  # noqa: E402
    ANOMALI, BLU, BOSHTI, DIVERGJENTE, GJELBER_DETI, MUAJT, NGJYRA_BLLOKU, PORTOKALL, RENDI_VLERES,
    SEKUENCIALE, TEKST, TEKST_2, lexo_te_dhenat, shkruaj_indeksin, stili_matplotlib)
from src.utils import FIGURAT_F3, ruaj_figuren  # noqa: E402

DOSJA = FIGURAT_F3 / "statik"


def ruaj(fig, emri: str) -> None:
    ruaj_figuren(fig, emri, DOSJA)
    plt.close(fig)


def euro_log(x, _=None) -> str:
    """Etiketat e boshtit log: 10, 1 mijë, 1 mln ..."""
    if x >= 1e6:
        return f"{x / 1e6:g} mln"
    if x >= 1e3:
        return f"{x / 1e3:g} mijë"
    return f"{x:g}"


# --------------------------------------------------------------------------------------------
def g1_histogram(df: pd.DataFrame) -> None:
    """Numerike kontinuale: histogram. Boshti x në shkallë log, sepse vlera shkon nga 1 € deri në 24 mln €."""
    x = df["vlera"]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    kufijte = np.logspace(np.log10(x.min()), np.log10(x.max()), 60)    # bin-a me gjerësi të barabartë në log
    ax.hist(x, bins=kufijte, color=BLU, edgecolor="white", linewidth=0.6)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(euro_log))
    for vlera, emri, stil in [(x.median(), "mediana", "-"), (x.mean(), "mesatarja", "--")]:
        ax.axvline(vlera, color=TEKST, linestyle=stil, linewidth=1.5)
        ax.text(vlera * 1.15, ax.get_ylim()[1] * 0.97, f"{emri}\n{vlera:,.0f} €", color=TEKST, fontsize=10, va="top",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 2})
    ax.set_xlabel("vlera e importit (€, shkallë log)")
    ax.set_ylabel("numri i importeve")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_title("1. Numerike: si shpërndahet vlera e importeve?")
    fig.text(0.01, -0.02, "Shumica e importeve janë ndërmjet 100 € dhe 10 mijë €. Mesatarja është 20 herë mbi "
             "medianën, sepse pak importe gjigante e tërheqin lart.", color=TEKST_2, fontsize=10)
    ruaj(fig, "01_1_numerike_histogram.png")


def g2_boxplot(df: pd.DataFrame) -> None:
    """Numerike sipas grupeve: boxplot i çmimit/kg sipas kontinentit (kutia = Q1–Q3, vija = mediana)."""
    kontinentet = (df[~df["kontinenti"].isin(["Jo-shtet", "E panjohur"])]
                   .groupby("kontinenti")["cmimi_per_kg"].median().sort_values().index.tolist())
    # boxplot-i llogaritet mbi log10: me shkallë lineare kufiri Q1 − 1.5·IQR del negativ dhe mustaqja s'ka kuptim
    te_dhena = [np.log10(df.loc[df["kontinenti"] == k, "cmimi_per_kg"]) for k in kontinentet]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    drejtimi = ({"orientation": "horizontal"} if "orientation" in inspect.signature(ax.boxplot).parameters
                else {"vert": False})                         # matplotlib ≥ 3.10 / më i vjetër
    bp = ax.boxplot(te_dhena, **drejtimi, whis=1.5, showfliers=False, widths=0.55, patch_artist=True,
                    medianprops={"color": TEKST, "linewidth": 2})
    for kuti in bp["boxes"]:
        kuti.set(facecolor="#cce3fd", edgecolor=BLU, linewidth=1.2)
    for el in bp["whiskers"] + bp["caps"]:
        el.set(color=BLU, linewidth=1.2)
    ax.set_yticks(range(1, len(kontinentet) + 1), [f"{k}  (n = {len(t):,})" for k, t in zip(kontinentet, te_dhena)])
    ax.xaxis.set_major_locator(mticker.MultipleLocator(1))
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: euro_log(10 ** v)))
    ax.grid(axis="x", color="#e7e7e7")
    ax.grid(axis="y", visible=False)
    for i, t in enumerate(te_dhena, 1):
        ax.text(t.median(), i + 0.36, f"{10 ** t.median():.1f} €/kg", ha="center", fontsize=9, color=TEKST)
    ax.set_xlabel("çmimi për kg (€, shkallë log); mustaqet = 1.5·IQR mbi log, pa pikat jashtë tyre")
    ax.set_title("2. Numerike sipas grupeve: çmimi për kg sipas kontinentit")
    ruaj(fig, "01_2_numerike_boxplot_kontinentet.png")


def g3_vendet(df: pd.DataFrame) -> None:
    """Nominale: shtylla horizontale, të renditura sipas vlerës; ngjyra = blloku tregtar (identitet)."""
    v = (df.groupby(["emri_vendit", "blloku"])["vlera"].sum().reset_index()
         .sort_values("vlera", ascending=False).head(15).iloc[::-1])
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.barh(v["emri_vendit"], v["vlera"] / 1e6, color=v["blloku"].map(NGJYRA_BLLOKU), height=0.7)
    totali = df["vlera"].sum()
    for i, (val, ) in enumerate(zip(v["vlera"])):
        ax.text(val / 1e6 + 8, i, f"{val / 1e6:,.0f} mln € ({val / totali:.1%})", va="center", fontsize=9, color=TEKST)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#e7e7e7")
    ax.set_xlabel("vlera e importit (mln €)")
    ax.set_xlim(0, v["vlera"].max() / 1e6 * 1.25)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in NGJYRA_BLLOKU.values()],
              labels=list(NGJYRA_BLLOKU), title="Blloku tregtar", loc="lower right")
    ax.set_title("3. Nominale: 15 partnerët kryesorë sipas vlerës së importit")
    ruaj(fig, "01_3_nominale_vendet.png")


def g4_pareto(df: pd.DataFrame) -> None:
    """Nominale + kumulative: Pareto. Shtyllat (pjesa %) dhe vija (pjesa kumulative %) kanë të njëjtin bosht në %."""
    s = df.groupby("emri_seksionit")["vlera"].sum().sort_values(ascending=False)
    pjesa = s / s.sum() * 100
    kum = pjesa.cumsum()
    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(s))
    ax.bar(x, pjesa, color=BLU, width=0.7, label="pjesa e seksionit (%)")
    ax.plot(x, kum, color=PORTOKALL, linewidth=2, marker="o", markersize=5, label="pjesa kumulative (%)")
    n80 = int((kum < 80).sum()) + 1
    ax.axhline(80, color=BOSHTI, linestyle="--", linewidth=1)
    ax.annotate(f"{n80} nga {len(s)} seksione = {kum.iloc[n80 - 1]:.0f}% e vlerës", xy=(n80 - 1, kum.iloc[n80 - 1]),
                xytext=(n80 + 1.5, 62), color=TEKST, fontsize=10, arrowprops={"arrowstyle": "->", "color": TEKST_2})
    ax.set_xticks(x, s.index, rotation=55, ha="right", fontsize=9)
    ax.set_ylim(0, 105)
    ax.set_ylabel("% e vlerës totale")
    ax.legend(loc="center right")
    ax.set_title("4. Nominale (Pareto): cilat seksione HS përbëjnë pjesën më të madhe të importit?")
    ruaj(fig, "01_4_nominale_pareto_seksionet.png")


def g5_ordinale(df: pd.DataFrame) -> None:
    """Ordinale: kategoritë e vlerës në rendin e tyre natyral (jo alfabetik). Krahasohet pjesa e numrit me pjesën e vlerës."""
    g = df.groupby("kategoria_vleres")["vlera"].agg(["size", "sum"]).loc[RENDI_VLERES]
    numri, vlera = g["size"] / g["size"].sum() * 100, g["sum"] / g["sum"].sum() * 100
    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(len(g))
    for dx, seria, ngjyra, emri in [(-0.19, numri, BLU, "% e numrit të importeve"),
                                    (0.19, vlera, PORTOKALL, "% e vlerës totale")]:
        ax.bar(x + dx, seria, width=0.36, color=ngjyra, label=emri)
        for xi, val in zip(x + dx, seria):
            ax.text(xi, val + 1.2, f"{val:.1f}%", ha="center", fontsize=9, color=TEKST)
    ax.set_xticks(x, [f"{k}\n(rendi {i})" for i, k in enumerate(RENDI_VLERES, 1)])
    ax.set_ylim(0, 105)
    ax.set_ylabel("%")
    ax.legend(loc="upper left")
    ax.set_title("5. Ordinale: kategoria e vlerës (4 grupe me numër të barabartë importesh)")
    fig.text(0.01, -0.03, "Çdo kategori ka 25% të importeve, por kategoria 'shumë e madhe' mban mbi 90% të vlerës.",
             color=TEKST_2, fontsize=10)
    ruaj(fig, "01_5_ordinale_kategoria_vleres.png")


def g6_kohore(df: pd.DataFrame) -> None:
    """Kohore: vijë sipas muajit. Vlera dhe taksat janë të dyja në mln €, prandaj ndajnë të njëjtin bosht."""
    m = df.groupby("muaji")[["vlera", "taksa_totale"]].sum() / 1e6
    fig, ax = plt.subplots(figsize=(11, 5.5))
    for kol, ngjyra, emri in [("vlera", BLU, "vlera e importit"), ("taksa_totale", PORTOKALL, "taksat e paguara")]:
        ax.plot(m.index, m[kol], color=ngjyra, linewidth=2.2, marker="o", markersize=6)
        ax.text(12.2, m[kol].iloc[-1], emri, color=TEKST, va="center", fontsize=10)
    i_max, i_min = m["vlera"].idxmax(), m["vlera"].idxmin()
    for i, fjala, dy in [(i_max, "maksimumi", 45), (i_min, "minimumi", -80)]:
        ax.annotate(f"{fjala}: {m.loc[i, 'vlera']:,.0f} mln € ({MUAJT[i - 1]})", xy=(i, m.loc[i, "vlera"]),
                    xytext=(i, m.loc[i, "vlera"] + dy), ha="left" if i == 1 else "center", fontsize=10,
                    color=TEKST, arrowprops={"arrowstyle": "-", "color": TEKST_2})
    ax.set_xticks(range(1, 13), MUAJT)
    ax.set_xlim(0.6, 13.6)
    ax.set_ylim(0, m["vlera"].max() * 1.2)
    ax.set_ylabel("mln €")
    ax.set_title("6. Kohore: importet dhe taksat sipas muajit, 2025")
    ruaj(fig, "01_6_kohore_mujore.png")


def g7_treemap(df: pd.DataFrame) -> None:
    """Hierarkike: treemap. Sipërfaqja e drejtkëndëshit = vlera e seksionit HS; ngjyra = e njëjta madhësi (sekuenciale)."""
    s = df.groupby("emri_seksionit")["vlera"].sum().sort_values(ascending=False)
    pjesa = s / s.sum()
    norma = mcolors.Normalize(vmin=0, vmax=pjesa.max())
    cmap = mcolors.LinearSegmentedColormap.from_list("blu", SEKUENCIALE)
    ngjyrat = [cmap(norma(p)) for p in pjesa]
    fig, ax = plt.subplots(figsize=(13, 7.5))
    kuti = squarify.squarify(squarify.normalize_sizes(s.values, 100, 60), 0, 0, 100, 60)
    for k, emri, p, ng in zip(kuti, s.index, pjesa, ngjyrat):
        ax.add_patch(plt.Rectangle((k["x"], k["y"]), k["dx"], k["dy"], facecolor=ng, edgecolor="white", linewidth=2))
        if k["dx"] * k["dy"] > 40:                                   # etiketë vetëm kur ka vend
            ngj_tekstit = "white" if norma(p) > 0.45 else TEKST
            emri_ndare = textwrap.fill(emri, max(8, int(k["dx"] * (1.2 if k["dx"] > 12 else 1.4))))     # ndaje emrin në rreshta sipas gjerësisë
            ax.text(k["x"] + 0.8, k["y"] + k["dy"] - 0.8, f"{emri_ndare}\n{p:.1%}", va="top", ha="left",
                    fontsize=10 if k["dx"] > 12 else 8, color=ngj_tekstit)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")
    ax.set_title("7. Hierarkike: struktura e importit sipas seksioneve HS (sipërfaqja = vlera)")
    fig.text(0.01, 0.02, "Seksioni HS ndahet më tej në kapituj (2 shifra), kode HS4 dhe HS10: hierarki me 4 nivele. "
             "Niveli i dytë shihet në treemap-in interaktiv.", color=TEKST_2, fontsize=10)
    ruaj(fig, "01_7_hierarkike_treemap.png")


def g8_hexbin(df: pd.DataFrame) -> None:
    """Relacionale: dy numerike. Me 254 mijë pika scatter-i bëhet njollë, prandaj hexbin numëron pikat në çdo gjashtëkëndësh."""
    d = df[(df["netweight"] > 0) & (df["vlera"] > 0)]
    fig, ax = plt.subplots(figsize=(10, 7))
    cmap = mcolors.LinearSegmentedColormap.from_list("blu", SEKUENCIALE)
    hb = ax.hexbin(np.log10(d["netweight"]), np.log10(d["vlera"]), gridsize=60, bins="log", cmap=cmap, mincnt=1)
    fig.colorbar(hb, ax=ax, label="numri i importeve (shkallë log)")
    a = d[d["eshte_anomali"] == 1]
    ax.scatter(np.log10(a["netweight"]), np.log10(a["vlera"]), s=9, color=ANOMALI, edgecolor="white", linewidth=0.4,
               label=f"anomali reale (n = {len(a):,})")
    ax.legend(loc="upper left")
    for boshti, f in [(ax.xaxis, lambda v, _: euro_log(10 ** v).replace("mijë", "t") + " kg"),
                      (ax.yaxis, lambda v, _: euro_log(10 ** v) + " €")]:
        boshti.set_major_formatter(mticker.FuncFormatter(f))
    ax.set_xlabel("pesha neto (shkallë log)")
    ax.set_ylabel("vlera (shkallë log)")
    ax.grid(False)
    r = np.corrcoef(np.log10(d["netweight"]), np.log10(d["vlera"]))[0, 1]
    ax.set_title(f"8. Relacionale: vlera kundrejt peshës (r mbi log = {r:.2f})")
    ruaj(fig, "01_8_relacionale_hexbin.png")


def g9_heatmap(df: pd.DataFrame) -> None:
    """Dy kategorike → heatmap. Indeksi = vlera e muajit / mesatarja mujore e seksionit × 100 (divergjente rreth 100)."""
    t = df.pivot_table(index="emri_seksionit", columns="muaji", values="vlera", aggfunc="sum", fill_value=0)
    t = t.loc[t.sum(axis=1).sort_values(ascending=False).index]
    indeksi = t.div(t.mean(axis=1), axis=0) * 100
    cmap = mcolors.LinearSegmentedColormap.from_list("div", DIVERGJENTE)
    fig, ax = plt.subplots(figsize=(12, 8.5))
    im = ax.imshow(indeksi.values, cmap=cmap, norm=mcolors.TwoSlopeNorm(vmin=40, vcenter=100, vmax=160), aspect="auto")
    for i in range(indeksi.shape[0]):
        for j in range(12):
            v = indeksi.iat[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.5,
                    color="white" if abs(v - 100) > 45 else TEKST)
    ax.set_xticks(range(12), MUAJT)
    ax.set_yticks(range(len(indeksi)), indeksi.index, fontsize=9)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.colorbar(im, ax=ax, label="indeksi (100 = mesatarja mujore e seksionit)", shrink=0.7)
    ax.set_title("9. Dy kategorike (heatmap): sezonaliteti i importit sipas seksionit HS")
    ruaj(fig, "01_9_heatmap_sezonaliteti.png")


def g10_binare(df: pd.DataFrame) -> None:
    """Binare: anomali reale po/jo. Dy panele me bosht të njëjtë (%): pjesa e numrit dhe pjesa e vlerës."""
    g = df.groupby("eshte_anomali")["vlera"].agg(["size", "sum"])
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    for a, kol, titulli in [(ax[0], "size", "% e numrit të importeve"), (ax[1], "sum", "% e vlerës totale")]:
        p = g[kol] / g[kol].sum() * 100
        a.bar(["normal", "anomali reale"], p.values, color=[GJELBER_DETI, ANOMALI], width=0.55)
        for x, v in enumerate(p.values):
            a.text(x, v + 2, f"{v:.1f}%", ha="center", fontsize=11, color=TEKST)
        a.set_title(titulli, fontsize=12)
        a.set_ylim(0, 110)
    ax[0].set_ylabel("%")
    fig.suptitle("10. Binare: anomalitë reale janë 0.6% e importeve, por pothuajse 1/5 e vlerës",
                 x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout()
    ruaj(fig, "01_10_binare_anomalite.png")


def main():
    stili_matplotlib()
    df = lexo_te_dhenat()
    print(f"Dataseti: {len(df):,} importe, {df['vlera'].sum() / 1e9:.2f} mld €\n")
    for g in [g1_histogram, g2_boxplot, g3_vendet, g4_pareto, g5_ordinale, g6_kohore, g7_treemap, g8_hexbin,
              g9_heatmap, g10_binare]:
        g(df)
    shkruaj_indeksin()


if __name__ == "__main__":
    main()
