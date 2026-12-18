"""Hapi 2 (faza 3): vizualizimi interaktiv me Plotly (faqe HTML që hapen në shfletues).

Statik = një pamje e fiksuar (PNG). Interaktiv = përdoruesi e eksploron vetë:
  hover (detajet e pikës), zoom, filtrim me legjendë, menu (dropdown), rrëshqitës (slider), animacion.

  Figura                               Interaktiviteti                          Tipi i të dhënave
  02_1_harta_vendet.html               hover + menu për treguesin               gjeografike
  02_2_seria_kohore.html               hover i unifikuar + menu + range slider   kohore
  02_3_treemap_hs.html                 klik për t'u zhytur në nivelin tjetër     hierarkike (4 nivele HS)
  02_4_sunburst_kontinentet.html       klik në kontinent → vendet                hierarkike gjeografike
  02_5_scatter_anomalite.html          hover me përshkrimin e mallit, filtrim     relacionale + binare
  02_6_garat_e_vendeve.html            animacion muaj pas muaji (play / slider)  kohore + nominale
  ../index.html                        faqja me lidhjet drejt të gjitha figurave (krijohet nga stili.py)

Skedarët përdorin Plotly nga CDN, prandaj janë të vegjël, por kërkojnë internet kur hapen.
Hyrja:  data/processed/faza2/importet_per_vizualizim_f2.csv
Daljet: reports/faza3/interaktiv/*.html
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.faza3_vizualizimi.stili import (  # noqa: E402
    ANOMALI, KATEGORIKE, MUAJT, NGJYRA_BLLOKU, SEKUENCIALE, TEKST, TEKST_2, iso3, lexo_te_dhenat, shkruaj_indeksin)
from src.utils import FIGURAT_F3  # noqa: E402

DOSJA = FIGURAT_F3 / "interaktiv"


def paraqitja(fig: go.Figure, titulli: str, nentitulli: str = "") -> go.Figure:
    """Stili i përbashkët: sfond i bardhë, rrjetë e hollë, titull majtas, hover me sfond të bardhë."""
    fig.update_layout(
        template="plotly_white", font={"family": "system-ui, Segoe UI, sans-serif", "size": 13, "color": TEKST},
        title={"text": f"<b>{titulli}</b><br><span style='font-size:13px;color:{TEKST_2}'>{nentitulli}</span>",
               "x": 0.01, "xanchor": "left", "y": 0.95, "yanchor": "top"},
        hoverlabel={"bgcolor": "white", "font_size": 13, "bordercolor": "#c2c2c2"},
        margin={"t": 130, "l": 60, "r": 30, "b": 50})
    return fig


def ruaj(fig: go.Figure, emri: str) -> None:
    DOSJA.mkdir(parents=True, exist_ok=True)
    # auto_play=False: animacioni nis vetëm kur përdoruesi shtyp ▶ (parazgjedhja e Plotly-t e nis vetë)
    fig.write_html(DOSJA / emri, include_plotlyjs="cdn", config={"displaylogo": False}, auto_play=False)
    print(f"  -> {emri}")


# --------------------------------------------------------------------------------------------
def harta(df: pd.DataFrame) -> None:
    """Choropleth: ngjyra e vendit = treguesi i zgjedhur. Menuja ndërron treguesin pa e rindërtuar figurën."""
    v = df.groupby(["kodi_vendit", "emri_vendit", "blloku"]).agg(
        vlera=("vlera", "sum"), taksa=("taksa_totale", "sum"), numri=("vlera", "size"),
        norma_doganore=("taksa_doganes", "sum")).reset_index()
    v["norma_doganore"] = v["norma_doganore"] / v["vlera"] * 100            # % e doganës ndaj vlerës
    v["iso3"] = v["kodi_vendit"].map(iso3)
    v = v.dropna(subset=["iso3"])
    v = v.groupby("iso3").agg({"emri_vendit": "first", "blloku": "first", "vlera": "sum", "taksa": "sum",
                               "numri": "sum", "norma_doganore": "mean"}).reset_index()
    v["pjesa"] = v["vlera"] / v["vlera"].sum() * 100

    treguesit = [   # (emri në menu, vlerat në log10 për ngjyrën, etiketat e shkallës)
        ("Vlera e importit (€)", np.log10(v["vlera"]), "€"),
        ("Taksat e paguara (€)", np.log10(v["taksa"].clip(lower=1)), "€"),
        ("Numri i deklaratave", np.log10(v["numri"]), ""),
    ]
    hover = ("<b>%{customdata[0]}</b> (%{customdata[1]})<br>Vlera: %{customdata[2]:,.0f} €"
             "<br>Pjesa: %{customdata[3]:.2f}%<br>Taksat: %{customdata[4]:,.0f} €"
             "<br>Deklarata: %{customdata[5]:,}<br>Norma doganore: %{customdata[6]:.1f}%<extra></extra>")
    custom = v[["emri_vendit", "blloku", "vlera", "pjesa", "taksa", "numri", "norma_doganore"]].values

    def shkalla(z, njesia):
        tick = np.arange(np.floor(z.min()), np.ceil(z.max()) + 1)
        tekst = [f"{10 ** t / 1e6:g} mln {njesia}" if t >= 6 else f"{10 ** t:,.0f} {njesia}" for t in tick]
        return {"tickvals": tick, "ticktext": tekst, "title": {"text": "shkallë log"}}

    emri0, z0, nj0 = treguesit[0]
    fig = go.Figure(go.Choropleth(locations=v["iso3"], z=z0, customdata=custom, hovertemplate=hover,
                                  colorscale=[[i / 6, c] for i, c in enumerate(SEKUENCIALE)],
                                  marker_line_color="white", marker_line_width=0.5, colorbar=shkalla(z0, nj0)))
    fig.update_geos(projection_type="natural earth", showcountries=True, countrycolor="#e7e7e7",
                    showframe=False, landcolor="#f4f4f4", showland=True, coastlinecolor="#c2c2c2")
    fig.update_layout(updatemenus=[{
        "buttons": [{"label": emri, "method": "restyle", "args": [{"z": [z], "colorbar": [shkalla(z, nj)]}]}
                    for emri, z, nj in treguesit],
        "x": 0.01, "y": 1.02, "xanchor": "left", "yanchor": "bottom", "bgcolor": "white"}], height=640)
    paraqitja(fig, "Nga vijnë importet e Kosovës?",
              "Zgjidhni treguesin në menu; kaloni mausin mbi vend për detajet. Ngjyra në shkallë log.")
    ruaj(fig, "02_1_harta_vendet.html")


def seria_kohore(df: pd.DataFrame) -> None:
    """Vija sipas muajit për çdo bllok tregtar; hover-i i unifikuar tregon të tria vlerat në të njëjtin muaj."""
    m = df.groupby(["data", "blloku"]).agg(vlera=("vlera", "sum"), taksa=("taksa_totale", "sum"),
                                          numri=("vlera", "size")).reset_index()
    fig = go.Figure()
    blloqet = ["BE", "CEFTA", "Tjetër"]
    for b in blloqet:
        d = m[m["blloku"] == b]
        fig.add_trace(go.Scatter(x=d["data"], y=d["vlera"] / 1e6, name=b, mode="lines+markers",
                                 line={"color": NGJYRA_BLLOKU[b], "width": 2.5}, marker={"size": 8},
                                 hovertemplate=f"{b}: %{{y:,.1f}}<extra></extra>"))
    treguesit = [("Vlera (mln €)", "vlera", 1e6), ("Taksat (mln €)", "taksa", 1e6), ("Numri i deklaratave", "numri", 1)]
    fig.update_layout(
        hovermode="x unified", height=560, yaxis_title="Vlera (mln €)", yaxis_rangemode="tozero",
        xaxis={"rangeslider": {"visible": True, "thickness": 0.06}, "tickmode": "array",
               "tickvals": sorted(m["data"].unique()), "ticktext": MUAJT},
        legend={"orientation": "h", "y": 1.02, "x": 1, "xanchor": "right", "yanchor": "bottom"},
        updatemenus=[{"buttons": [{
            "label": emri, "method": "update",
            "args": [{"y": [m.loc[m["blloku"] == b, kol] / pjesto for b in blloqet]}, {"yaxis.title.text": emri}]}
            for emri, kol, pjesto in treguesit],
            "x": 0.01, "y": 1.04, "xanchor": "left", "yanchor": "bottom", "bgcolor": "white"}])
    paraqitja(fig, "Importet sipas muajit dhe bllokut tregtar, 2025",
              "Menu: vlera / taksat / numri. Tërhiqni rrëshqitësin poshtë për të zgjedhur periudhën; klik në legjendë fsheh një seri.")
    ruaj(fig, "02_2_seria_kohore.html")


def treemap(df: pd.DataFrame) -> None:
    """Treemap me 3 nivele: seksioni → kapitulli → kodi HS4. Klik mbi një kuti për t'u zhytur brenda saj."""
    t = df.groupby(["emri_seksionit", "kapitulli_hs", "kodi_hs4"]).agg(
        vlera=("vlera", "sum"), pershkrimi=("pershkrimi", "first")).reset_index()
    t["kapitulli"] = "Kapitulli " + t["kapitulli_hs"]
    t["hs4"] = t["kodi_hs4"] + " " + t["pershkrimi"].str[:40]
    fig = px.treemap(t, path=[px.Constant("Të gjitha importet"), "emri_seksionit", "kapitulli", "hs4"], values="vlera",
                     color="vlera", color_continuous_scale=SEKUENCIALE, maxdepth=3,
                     range_color=(0, t.groupby("emri_seksionit")["vlera"].sum().max() / 4))
    fig.update_traces(hovertemplate="<b>%{label}</b><br>Vlera: %{value:,.0f} €<br>"
                                    "Pjesa në nivelin sipër: %{percentParent:.1%}<br>Pjesa totale: %{percentRoot:.1%}"
                                    "<extra></extra>", texttemplate="%{label}<br>%{percentRoot:.1%}",
                      marker={"line": {"color": "white", "width": 1}}, root_color="#f4f4f4")
    fig.update_layout(height=700, coloraxis_showscale=False)
    paraqitja(fig, "Hierarkia e mallrave: seksioni → kapitulli → kodi HS4",
              "Klikoni mbi një kuti për të hyrë brenda saj; klikoni lart (rrënjën) për t'u kthyer.")
    ruaj(fig, "02_3_treemap_hs.html")


def sunburst(df: pd.DataFrame) -> None:
    """Sunburst: kontinenti → vendi. Vendet e vogla bashkohen në 'Të tjera' që grafiku të mbetet i lexueshëm."""
    v = df[df["kontinenti"] != "E panjohur"].groupby(["kontinenti", "emri_vendit"])["vlera"].sum().reset_index()
    kufiri = v["vlera"].sum() * 0.005                                           # vendet nën 0.5% → "Të tjera"
    v.loc[v["vlera"] < kufiri, "emri_vendit"] = "Të tjera"
    v = v.groupby(["kontinenti", "emri_vendit"])["vlera"].sum().reset_index()
    kontinentet = v.groupby("kontinenti")["vlera"].sum().sort_values(ascending=False).index
    ngjyrat = {k: KATEGORIKE[i] if i < 3 else "#a8a8a8" for i, k in enumerate(kontinentet)}   # 3 të parët me ngjyrë
    fig = px.sunburst(v, path=["kontinenti", "emri_vendit"], values="vlera", color="kontinenti",
                      color_discrete_map=ngjyrat)
    fig.update_traces(hovertemplate="<b>%{label}</b><br>Vlera: %{value:,.0f} €<br>"
                                    "Pjesa në kontinent: %{percentParent:.1%}<br>Pjesa totale: %{percentRoot:.1%}"
                                    "<extra></extra>", insidetextorientation="radial",
                      marker={"line": {"color": "white", "width": 1.5}})
    fig.update_layout(height=700)
    paraqitja(fig, "Importet sipas kontinentit dhe vendit",
              "Klikoni një kontinent për të parë vetëm vendet e tij. Vendet nën 0.5% të totalit janë te 'Të tjera'.")
    ruaj(fig, "02_4_sunburst_kontinentet.html")


def scatter_anomalite(df: pd.DataFrame) -> None:
    """Scatter vlerë–peshë: 1,507 anomalitë reale + një mostër 8,000 importesh normale (të gjitha do ta rëndonin faqen)."""
    d = df[(df["netweight"] > 0) & (df["grupi_zbulimit"] != "gabim")].copy()
    normale = d[d["eshte_anomali"] == 0].sample(8000, random_state=42)
    anomalite = d[d["eshte_anomali"] == 1]
    fig = go.Figure()
    for emri, pjesa, ngjyra, madh in [("Normale (mostër 8,000)", normale, "#9dc8f7", 5),
                                     (f"Anomali reale ({len(anomalite):,})", anomalite, ANOMALI, 7)]:
        fig.add_trace(go.Scattergl(
            x=pjesa["netweight"], y=pjesa["vlera"], mode="markers", name=emri,
            marker={"color": ngjyra, "size": madh, "line": {"color": "white", "width": 0.5}},
            customdata=pjesa[["emri_vendit", "kodi_hs4", "pershkrimi", "cmimi_per_kg", "drejtimi_cmimit"]].values,
            hovertemplate="<b>%{customdata[2]}</b> (HS4 %{customdata[1]})<br>Vendi: %{customdata[0]}"
                          "<br>Vlera: %{y:,.0f} €<br>Pesha: %{x:,.1f} kg<br>Çmimi: %{customdata[3]:,.2f} €/kg"
                          "<br>Çmimi kundrejt mallit: %{customdata[4]}<extra></extra>"))
    fig.update_xaxes(type="log", title="Pesha neto (kg, shkallë log)")
    fig.update_yaxes(type="log", title="Vlera (€, shkallë log)")
    fig.update_layout(height=650, legend={"orientation": "h", "y": 1.02, "x": 1, "xanchor": "right", "yanchor": "bottom"})
    paraqitja(fig, "Anomalitë reale nga faza 2: ku bien në raportin vlerë–peshë?",
              "Kaloni mausin mbi një pikë për mallin dhe vendin; zgjidhni një zonë për zoom; dy-klik për t'u kthyer.")
    ruaj(fig, "02_5_scatter_anomalite.html")


def gara_vendeve(df: pd.DataFrame) -> None:
    """Animacion: vlera kumulative e 10 partnerëve kryesorë, muaj pas muaji (butoni Play ose rrëshqitësi)."""
    top = df.groupby("emri_vendit")["vlera"].sum().nlargest(10).index
    m = (df[df["emri_vendit"].isin(top)].pivot_table(index="muaji", columns="emri_vendit", values="vlera",
                                                     aggfunc="sum", fill_value=0).cumsum() / 1e6)
    gjata = m.reset_index().melt(id_vars="muaji", var_name="vendi", value_name="kumulative")
    gjata["muaji_emri"] = gjata["muaji"].map(lambda x: f"{x:02d} {MUAJT[x - 1]}")
    blloku = df.drop_duplicates("emri_vendit").set_index("emri_vendit")["blloku"]
    gjata["blloku"] = gjata["vendi"].map(blloku)
    fig = px.bar(gjata, x="kumulative", y="vendi", color="blloku", orientation="h", animation_frame="muaji_emri",
                 color_discrete_map=NGJYRA_BLLOKU, range_x=[0, gjata["kumulative"].max() * 1.1],
                 category_orders={"vendi": list(top), "blloku": ["BE", "CEFTA", "Tjetër"]},
                 text=gjata["kumulative"].map(lambda v: f"{v:,.0f}"))
    fig.update_traces(textposition="outside", hovertemplate="%{y}: %{x:,.1f} mln €<extra></extra>")
    fig.update_layout(height=600, xaxis_title="Vlera kumulative që nga janari (mln €)", yaxis_title="",
                      legend_title="Blloku")
    fig.layout.sliders[0].currentvalue.prefix = "Muaji: "                   # në vend të "muaji_emri="
    paraqitja(fig, "Si rritet importi nga 10 partnerët kryesorë gjatë vitit",
              "Shtypni ▶ për animacionin ose tërhiqni rrëshqitësin te muaji që doni.")
    ruaj(fig, "02_6_garat_e_vendeve.html")


def main():
    df = lexo_te_dhenat()
    print(f"Dataseti: {len(df):,} importe\n")
    for f in [harta, seria_kohore, treemap, sunburst, scatter_anomalite, gara_vendeve]:
        f(df)
    shkruaj_indeksin()


if __name__ == "__main__":
    main()
