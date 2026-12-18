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

