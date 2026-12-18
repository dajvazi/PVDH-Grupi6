"""Hapi 3 (faza 3): vizualizimi i të dhënave shumëdimensionale dhe përgatitja e të dhënave për Tableau.

Problemi: ekrani ka 2 dimensione, ndërsa një import ka shumë veti (vlera, pesha, taksat, çmimi, vendi, malli...).
Teknikat:
  Figura                                Teknika                                   Sa dimensione
  03_1_matrica_scatter.png              matrica scatter (çdo çift vetish)        4 numerike + 1 ngjyrë
  03_2_koordinatat_paralele.html        koordinatat paralele (interaktive)       6 veti për çdo vend
  03_3_pca_vendet.png                   PCA: 20 dimensione → 2                   20 (pjesët e seksioneve HS)
  03_4_flluskat_seksionet.html          bubble chart: x, y, madhësia, ngjyra     4 veti për çdo seksion
  03_5_radar_partneret.html             radar (koordinata polare)                6 veti për 3 vende
  03_6_heatmap_vend_seksion.png         heatmap vend × seksion                   15 × 20 qeliza

Pjesa e dytë: skedarët CSV për Tableau Public (data/tableau/), ku bëhet dashboard-i interaktiv.

Hyrja:  data/processed/faza2/importet_per_vizualizim_f2.csv
Daljet: reports/faza3/shumedimensional/*, data/tableau/*.csv
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.faza3_vizualizimi.stili import (  # noqa: E402
    KATEGORIKE, NGJYRA_BLLOKU, SEKUENCIALE, TEKST, TEKST_2, iso3, lexo_te_dhenat, shkruaj_indeksin,
    stili_matplotlib)
from src.utils import FIGURAT_F3, TABLEAU, ruaj, ruaj_figuren  # noqa: E402

DOSJA = FIGURAT_F3 / "shumedimensional"


def ruaj_png(fig, emri: str) -> None:
    ruaj_figuren(fig, emri, DOSJA)
    plt.close(fig)


def ruaj_html(fig: go.Figure, emri: str, titulli: str, nentitulli: str, djathtas: int = 40) -> None:
    fig.update_layout(template="plotly_white", font={"family": "system-ui, Segoe UI, sans-serif", "size": 13},
                      title={"text": f"<b>{titulli}</b><br><span style='font-size:13px;color:{TEKST_2}'>{nentitulli}</span>",
                             "x": 0.01, "y": 0.95, "yanchor": "top"},
                      hoverlabel={"bgcolor": "white"}, margin={"t": 120, "l": 70, "r": djathtas, "b": 50})
    DOSJA.mkdir(parents=True, exist_ok=True)
    fig.write_html(DOSJA / emri, include_plotlyjs="cdn", config={"displaylogo": False})
    print(f"  -> {emri}")


def profili_vendeve(df: pd.DataFrame, n: int = 40) -> pd.DataFrame:
    """Një rresht për çdo vend (n partnerët kryesorë), me 6 veti të përmbledhura."""
    v = df.groupby(["emri_vendit", "blloku"]).agg(
        vlera=("vlera", "sum"), deklarata=("vlera", "size"), dogana=("taksa_doganes", "sum"),
        cmimi_median=("cmimi_per_kg", "median"), vlera_mediane=("vlera", "median"),
        anomali=("eshte_anomali", "mean")).reset_index()
    v["norma_doganore"] = v["dogana"] / v["vlera"] * 100
    v["anomali"] = v["anomali"] * 100
    return v.nlargest(n, "vlera").reset_index(drop=True)


# --------------------------------------------------------------------------------------------
def matrica_scatter(df: pd.DataFrame) -> None:
    """Matrica scatter: çdo qelizë është scatter i dy vetive; diagonalja = shpërndarja e një vetie (KDE)."""
    vetite = {"vlera": "log vlera", "netweight": "log pesha", "taksa_totale": "log taksa", "cmimi_per_kg": "log çmimi/kg"}
    d = df[(df[list(vetite)] > 0).all(axis=1)].sample(4000, random_state=42)
    m = pd.DataFrame({emri: np.log10(d[k]) for k, emri in vetite.items()})
    m["Blloku"] = d["blloku"].values
    g = sns.pairplot(m, hue="Blloku", hue_order=["BE", "CEFTA", "Tjetër"], palette=NGJYRA_BLLOKU, corner=True,
                     diag_kind="kde", plot_kws={"s": 8, "alpha": 0.5, "linewidth": 0}, height=2.4)
    g.figure.suptitle("1. Matrica scatter: 4 veti numerike (log10) dhe blloku tregtar si ngjyrë",
                      x=0.02, ha="left", y=1.02, fontsize=14, fontweight="bold")
    g.figure.text(0.02, -0.02, "Mostër e rastit me 4,000 importe. Vlera–pesha dhe vlera–taksa janë të lidhura fort; "
                  "çmimi/kg bie kur pesha rritet.", color=TEKST_2, fontsize=10)
    ruaj_png(g.figure, "03_1_matrica_scatter.png")


def koordinatat_paralele(df: pd.DataFrame) -> None:
    """Koordinatat paralele: çdo vend është një vijë që kalon nëpër 6 boshte. Tërhiqni mbi një bosht për filtrim."""
    v = profili_vendeve(df)
    kodi_bllokut = v["blloku"].map({"BE": 0, "CEFTA": 1, "Tjetër": 2})
    boshtet = [
        dict(label="Blloku", values=kodi_bllokut, tickvals=[0, 1, 2], ticktext=["BE", "CEFTA", "Tjetër"]),
        dict(label="Vlera (log10 €)", values=np.log10(v["vlera"])),
        dict(label="Deklarata (log10)", values=np.log10(v["deklarata"])),
        dict(label="Norma doganore (%)", values=v["norma_doganore"]),
        dict(label="Çmimi median (log10 €/kg)", values=np.log10(v["cmimi_median"])),
        dict(label="Vlera mediane (log10 €)", values=np.log10(v["vlera_mediane"])),
        dict(label="Anomali (% e deklaratave)", values=v["anomali"]),
    ]
    fig = go.Figure(go.Parcoords(
        line={"color": kodi_bllokut, "colorscale": [[0, NGJYRA_BLLOKU["BE"]], [0.5, NGJYRA_BLLOKU["CEFTA"]],
                                                    [1, NGJYRA_BLLOKU["Tjetër"]]], "cmin": 0, "cmax": 2},
        dimensions=boshtet, labelangle=0, labelfont={"size": 12}, tickfont={"size": 11}))
    fig.update_layout(height=600)
    ruaj_html(fig, "03_2_koordinatat_paralele.html", "Koordinatat paralele: 40 partnerët kryesorë në 7 veti",
              "Çdo vijë = një vend (blu BE, portokalli CEFTA, gjelbër Tjetër). Tërhiqni mausin vertikalisht mbi "
              "një bosht për të filtruar; tërhiqni emrin e boshtit për ta zhvendosur.", djathtas=130)


def pca_vendet(df: pd.DataFrame) -> None:
    """PCA: çdo vend ka 20 veti (pjesa % e çdo seksioni HS në importin e tij). PCA i projekton në 2 boshte."""
    top = df.groupby("emri_vendit")["vlera"].sum().nlargest(30).index
    d = df[df["emri_vendit"].isin(top)]
    pjeset = d.pivot_table(index="emri_vendit", columns="emri_seksionit", values="vlera", aggfunc="sum", fill_value=0)
    pjeset = pjeset.div(pjeset.sum(axis=1), axis=0) * 100
    X = StandardScaler().fit_transform(pjeset)
    pca = PCA(n_components=2, random_state=42)
    Z = pca.fit_transform(X)
    blloku = df.drop_duplicates("emri_vendit").set_index("emri_vendit")["blloku"]

    fig, ax = plt.subplots(figsize=(11, 8))
    for b, ngjyra in NGJYRA_BLLOKU.items():
        maska = pjeset.index.map(blloku).values == b
        ax.scatter(Z[maska, 0], Z[maska, 1], s=70, color=ngjyra, edgecolor="white", linewidth=1.5, label=b, zorder=3)
    for (x, y), emri in zip(Z, pjeset.index):
        ax.annotate(emri, (x, y), xytext=(5, 4), textcoords="offset points", fontsize=8.5, color=TEKST)
    # shigjetat: 4 seksionet që ndikojnë më shumë në boshtet (ngarkesat)
    ngarkesat = pd.DataFrame(pca.components_.T, index=pjeset.columns, columns=["PC1", "PC2"])
    kryesoret = (ngarkesat ** 2).sum(axis=1).nlargest(4).index
    shkalla = np.abs(Z).max() * 0.8
    for s in kryesoret:
        x, y = ngarkesat.loc[s] * shkalla
        ax.annotate("", xy=(x, y), xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": TEKST_2, "lw": 1.3})
        ax.text(x * 1.08, y * 1.08, s, color=TEKST_2, fontsize=9, ha="center", style="italic")
    ax.axhline(0, color="#e7e7e7", zorder=0)
    ax.axvline(0, color="#e7e7e7", zorder=0)
    ax.grid(False)
    v1, v2 = pca.explained_variance_ratio_ * 100
    ax.set_xlabel(f"PC1 ({v1:.1f}% e variancës)")
    ax.set_ylabel(f"PC2 ({v2:.1f}% e variancës)")
    ax.legend(title="Blloku", loc="best")
    ax.set_title("3. PCA: 30 partnerët sipas strukturës së importit (20 seksione HS → 2 boshte)")
    fig.text(0.01, -0.02, "Vendet afër njëri-tjetrit importojnë të njëjtat lloje mallrash. Shigjetat tregojnë "
             "seksionet që i ndajnë më shumë vendet.", color=TEKST_2, fontsize=10)
    ruaj_png(fig, "03_3_pca_vendet.png")
    print(f"     PCA: PC1 {v1:.1f}% + PC2 {v2:.1f}% = {v1 + v2:.1f}% e variancës")


def flluskat_seksionet(df: pd.DataFrame) -> None:
    """Bubble chart: 4 veti njëherësh. x = çmimi median/kg, y = norma doganore, madhësia = vlera, ngjyra = % anomali."""
    s = df.groupby("emri_seksionit").agg(
        vlera=("vlera", "sum"), dogana=("taksa_doganes", "sum"), cmimi=("cmimi_per_kg", "median"),
        anomali=("eshte_anomali", "mean"), deklarata=("vlera", "size")).reset_index()
    s["norma"] = s["dogana"] / s["vlera"] * 100
    s["anomali"] *= 100
    fig = go.Figure(go.Scatter(
        x=s["cmimi"], y=s["norma"], mode="markers+text", text=s["emri_seksionit"], textposition="top center",
        textfont={"size": 10, "color": TEKST_2},
        marker={"size": s["vlera"], "sizemode": "area", "sizeref": 2 * s["vlera"].max() / 70 ** 2, "sizemin": 4,
                "color": s["anomali"], "colorscale": SEKUENCIALE, "showscale": True,
                "colorbar": {"title": {"text": "% anomali"}}, "line": {"color": "white", "width": 1.5}},
        customdata=s[["vlera", "deklarata", "anomali"]].values,
        hovertemplate="<b>%{text}</b><br>Çmimi median: %{x:,.2f} €/kg<br>Norma doganore: %{y:.1f}%"
                      "<br>Vlera: %{customdata[0]:,.0f} €<br>Deklarata: %{customdata[1]:,}"
                      "<br>Anomali: %{customdata[2]:.2f}%<extra></extra>"))
    fig.update_xaxes(type="log", title="Çmimi median (€/kg, shkallë log)")
    fig.update_yaxes(title="Norma doganore (dogana / vlera, %)", rangemode="tozero")
    fig.update_layout(height=680)
    ruaj_html(fig, "03_4_flluskat_seksionet.html", "Bubble chart: 20 seksionet HS në 4 dimensione",
              "x = çmimi/kg, y = norma doganore, madhësia = vlera e importit, ngjyra = % e anomalive reale.")


def radar_partneret(df: pd.DataFrame) -> None:
    """Radar: 3 partnerët kryesorë në 6 veti, secila e shkallëzuar 0–1 (min–max ndërmjet 40 vendeve kryesore)."""
    v = profili_vendeve(df).set_index("emri_vendit")
    vetite = {"vlera": "Vlera", "deklarata": "Deklarata", "norma_doganore": "Norma doganore",
              "cmimi_median": "Çmimi median/kg", "vlera_mediane": "Vlera mediane", "anomali": "% anomali"}
    m = v[list(vetite)].copy()
    for k in ["vlera", "deklarata", "cmimi_median", "vlera_mediane"]:
        m[k] = np.log10(m[k])                                              # shkallë log për vetitë e shtrembëruara
    m = (m - m.min()) / (m.max() - m.min())                                # min-max 0–1
    fig = go.Figure()
    for i, vendi in enumerate(v.index[:3]):
        r = m.loc[vendi].tolist()
        fig.add_trace(go.Scatterpolar(r=r + r[:1], theta=list(vetite.values()) + [list(vetite.values())[0]],
                                      name=vendi, fill="toself", opacity=0.55,
                                      line={"color": KATEGORIKE[i], "width": 2},
                                      hovertemplate=f"{vendi}<br>%{{theta}}: %{{r:.2f}}<extra></extra>"))
    fig.update_layout(height=620, polar={"radialaxis": {"range": [0, 1], "tickvals": [0, 0.5, 1]}})
    ruaj_html(fig, "03_5_radar_partneret.html", "Radar: Gjermania, Turqia dhe Kina në 6 veti",
              "Çdo veti e shkallëzuar 0–1 ndërmjet 40 partnerëve kryesorë (log për vlerat e shtrembëruara).")


def heatmap_vend_seksion(df: pd.DataFrame) -> None:
    """Heatmap: 15 vende × 20 seksione. Qeliza = pjesa (%) e seksionit në importin nga ai vend (rreshti mblidhet në 100)."""
    top = df.groupby("emri_vendit")["vlera"].sum().nlargest(15).index
    t = df[df["emri_vendit"].isin(top)].pivot_table(index="emri_vendit", columns="emri_seksionit", values="vlera",
                                                    aggfunc="sum", fill_value=0).loc[top]
    t = t.div(t.sum(axis=1), axis=0) * 100
    t = t[t.mean().sort_values(ascending=False).index]
    cmap = mcolors.LinearSegmentedColormap.from_list("blu", ["#ffffff"] + SEKUENCIALE)
    fig, ax = plt.subplots(figsize=(14, 7.5))
    im = ax.imshow(t.values, cmap=cmap, vmin=0, vmax=60, aspect="auto")
    for i in range(t.shape[0]):
        for j in range(t.shape[1]):
            if t.iat[i, j] >= 5:                                           # vetëm vlerat e rëndësishme, jo çdo qelizë
                ax.text(j, i, f"{t.iat[i, j]:.0f}", ha="center", va="center", fontsize=8,
                        color="white" if t.iat[i, j] > 30 else TEKST)
    ax.set_xticks(range(t.shape[1]), t.columns, rotation=55, ha="right", fontsize=9)
    ax.set_yticks(range(t.shape[0]), t.index, fontsize=10)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.colorbar(im, ax=ax, label="% e importit nga vendi", shrink=0.8)
    ax.set_title("6. Heatmap vend × seksion: çfarë importojmë nga secili partner (numrat ≥ 5%)")
    ruaj_png(fig, "03_6_heatmap_vend_seksion.png")


# --------------------------------------------------------------------------------------------
def eksporti_tableau(df: pd.DataFrame) -> None:
    """Tre skedarë për Tableau: (1) çdo deklaratë, (2) përmbledhja sipas vendit, (3) seksion × muaj."""
    kol = ["data", "muaji", "tremujori", "kodi_vendit", "emri_vendit", "kontinenti", "blloku", "seksioni_hs",
           "emri_seksionit", "kapitulli_hs", "kodi_hs4", "pershkrimi", "vlera", "netweight", "taksa_doganes",
           "taksa_akcizes", "taksa_tvsh", "taksa_totale", "cmimi_per_kg", "kategoria_vleres", "intervali_doganor",
           "eshte_anomali", "grupi_zbulimit", "drejtimi_cmimit"]
    d = df[kol].copy()
    d["iso3"] = d["kodi_vendit"].map(iso3)          # Tableau e njeh vendin nga kodi ISO-3 (roli gjeografik)
    d["data"] = d["data"].dt.strftime("%Y-%m-%d")
    ruaj(d, "importet_tableau.csv", TABLEAU)

    v = df.groupby(["kodi_vendit", "emri_vendit", "kontinenti", "blloku"]).agg(
        vlera=("vlera", "sum"), taksa_totale=("taksa_totale", "sum"), taksa_doganes=("taksa_doganes", "sum"),
        deklarata=("vlera", "size"), anomali=("eshte_anomali", "sum"), cmimi_median=("cmimi_per_kg", "median")
    ).reset_index()
    v["iso3"] = v["kodi_vendit"].map(iso3)
    v["norma_doganore_%"] = (v["taksa_doganes"] / v["vlera"] * 100).round(2)
    v["pjesa_%"] = (v["vlera"] / v["vlera"].sum() * 100).round(3)
    ruaj(v.sort_values("vlera", ascending=False), "tableau_vendet.csv", TABLEAU)

    sm = df.groupby(["seksioni_hs", "emri_seksionit", "muaji"]).agg(
        vlera=("vlera", "sum"), taksa_totale=("taksa_totale", "sum"), deklarata=("vlera", "size"),
        anomali=("eshte_anomali", "sum")).reset_index()
    ruaj(sm, "tableau_seksion_muaj.csv", TABLEAU)


def main():
    stili_matplotlib()
    df = lexo_te_dhenat()
    print(f"Dataseti: {len(df):,} importe\n")
    for f in [matrica_scatter, koordinatat_paralele, pca_vendet, flluskat_seksionet, radar_partneret,
              heatmap_vend_seksion]:
        f(df)
    shkruaj_indeksin()
    print("\nSkedarët për Tableau Public:")
    eksporti_tableau(df)


if __name__ == "__main__":
    main()
