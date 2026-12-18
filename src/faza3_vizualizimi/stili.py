"""Stili i përbashkët i figurave të fazës 3: ngjyrat, emrat e muajve, leximi i të dhënave.

Ngjyrat zgjidhen sipas punës që bëjnë (jo sipas shijes):
  - kategorike (identiteti): ngjyra të ndryshme në rend të fiksuar, p.sh. BE / CEFTA / Tjetër
  - sekuenciale (madhësia): një ngjyrë nga e çelëta në të errët, p.sh. heatmap, harta
  - divergjente (mbi/nën një mes): dy ngjyra me gri në mes, p.sh. indeksi i sezonalitetit (100 = mesatarja)
Rendi i ngjyrave kategorike është i testuar për daltonizëm, prandaj nuk ndërrohet.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.utils import lexo_f2  # noqa: E402

# Kategorike (rend i fiksuar)
BLU, PORTOKALL, GJELBER_DETI, VERDHE, ROZE, GJELBER, VJOLLCE, KUQ = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
KATEGORIKE = [BLU, PORTOKALL, GJELBER_DETI, VERDHE, ROZE, GJELBER, VJOLLCE, KUQ]
NGJYRA_BLLOKU = {"BE": BLU, "CEFTA": PORTOKALL, "Tjetër": GJELBER_DETI}

# Sekuenciale (blu, nga e çelëta në të errët) dhe divergjente (blu ↔ gri ↔ kuq)
SEKUENCIALE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGJENTE = ["#1757ac", "#519ced", "#b6d5f8", "#efefef", "#f6b8b8", "#ec4647", "#b32728"]

# Statusi (vetëm për gjendje, gjithmonë me etiketë): anomalia
ANOMALI = "#dc3c3d"

# Boja e tekstit dhe e boshteve
TEKST, TEKST_2, RRJETA, BOSHTI = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

MUAJT = ["Jan", "Shk", "Mar", "Pri", "Maj", "Qer", "Kor", "Gus", "Sht", "Tet", "Nën", "Dhj"]
RENDI_VLERES = ["e vogël", "mesatare", "e madhe", "shumë e madhe"]
RENDI_DOGANOR = ["0%", "0-5%", "5-10%", ">10%"]


def stili_matplotlib() -> None:
    """Boshte të lehta, pa kornizë sipër/djathtas, rrjetë horizontale e hollë, tekst gri për boshtet."""
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11, "figure.facecolor": "white",
        "axes.facecolor": "white", "axes.edgecolor": BOSHTI, "axes.linewidth": 1,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlepad": 12, "axes.labelcolor": TEKST_2, "axes.labelsize": 11,
        "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True, "grid.color": RRJETA, "grid.linewidth": 0.8,
        "xtick.color": TEKST_2, "ytick.color": TEKST_2, "xtick.major.size": 0, "ytick.major.size": 0,
        "legend.frameon": False, "legend.fontsize": 10, "text.color": TEKST,
        "savefig.facecolor": "white",
    })


def lexo_te_dhenat() -> pd.DataFrame:
    """Lexon datasetin e fazës 2 (pa gabimet) dhe shton kolonat që i duhen vizualizimit."""
    df = lexo_f2("importet_per_vizualizim_f2.csv")
    df["blloku"] = "Tjetër"
    df.loc[df["nga_BE"] == 1, "blloku"] = "BE"
    df.loc[df["nga_CEFTA"] == 1, "blloku"] = "CEFTA"
    df["emri_muajit"] = df["muaji"].map(lambda m: MUAJT[m - 1])
    df["data"] = pd.to_datetime(df["data"])
    return df


def iso3(kodi: str) -> str | None:
    """Kodi ISO me 2 shkronja → 3 shkronja (hartat e Plotly-t e kërkojnë ISO-3).

    Dogana përdor disa kode të veta: XS = Serbia, XC = Ceuta (Spanjë), AN = Antilet Holandeze (sot Curaçao).
    XX (prodhime vendore) dhe XY (mallra të denacionalizuara) nuk janë shtete, prandaj s'kanë vend në hartë.
    """
    import pycountry
    vecante = {"XS": "SRB", "XC": "ESP", "AN": "CUW"}
    if kodi in vecante:
        return vecante[kodi]
    vendi = pycountry.countries.get(alpha_2=kodi)
    return vendi.alpha_3 if vendi else None


PERSHKRIMET = {   # skedari → (titulli, përshkrimi) për faqen reports/faza3/index.html
    "01_1_numerike_histogram.png": ("Histogram (numerike)", "Shpërndarja e vlerës, boshti x në log; mediana kundrejt mesatares."),
    "01_2_numerike_boxplot_kontinentet.png": ("Boxplot (numerike sipas grupeve)", "Çmimi/kg sipas kontinentit: Q1, mediana, Q3."),
    "01_3_nominale_vendet.png": ("Shtylla (nominale)", "15 partnerët kryesorë, ngjyra sipas bllokut BE / CEFTA / Tjetër."),
    "01_4_nominale_pareto_seksionet.png": ("Pareto (nominale)", "9 nga 20 seksione HS përbëjnë 84% të vlerës."),
    "01_5_ordinale_kategoria_vleres.png": ("Shtylla në rend (ordinale)", "Çdo kategori 25% e importeve, por 'shumë e madhe' 96% e vlerës."),
    "01_6_kohore_mujore.png": ("Vijë (kohore)", "Vlera dhe taksat sipas muajit."),
    "01_7_hierarkike_treemap.png": ("Treemap (hierarkike)", "Struktura sipas seksioneve HS."),
    "01_8_relacionale_hexbin.png": ("Hexbin (relacionale)", "Vlera kundrejt peshës për 254 mijë importe, me anomalitë."),
    "01_9_heatmap_sezonaliteti.png": ("Heatmap (dy kategorike)", "Sezonaliteti: seksioni HS × muaji."),
    "01_10_binare_anomalite.png": ("Shtylla (binare)", "Anomalitë: 0.6% e importeve, 19% e vlerës."),
    "02_1_harta_vendet.html": ("Harta e partnerëve", "Choropleth me menu: vlera, taksat ose numri i deklaratave."),
    "02_2_seria_kohore.html": ("Seria kohore", "Vijat mujore për BE, CEFTA dhe të tjerët, me range slider dhe menu."),
    "02_3_treemap_hs.html": ("Treemap i kodeve HS", "Seksioni → kapitulli → HS4; klikimi zhytet në nivelin tjetër."),
    "02_4_sunburst_kontinentet.html": ("Sunburst kontinent → vend", "Klikimi zgjeron kontinentin."),
    "02_5_scatter_anomalite.html": ("Scatter i anomalive", "Çdo anomali reale me mallin dhe vendin në hover."),
    "02_6_garat_e_vendeve.html": ("Animacioni mujor", "Vlera kumulative e 10 partnerëve kryesorë, muaj pas muaji."),
    "03_1_matrica_scatter.png": ("Matrica scatter", "4 veti numerike në çifte, ngjyra sipas bllokut."),
    "03_2_koordinatat_paralele.html": ("Koordinatat paralele", "40 vende në 7 veti; filtrim me tërheqje mbi boshte."),
    "03_3_pca_vendet.png": ("PCA", "30 vende: 20 dimensione (seksionet HS) të projektuara në 2."),
    "03_4_flluskat_seksionet.html": ("Bubble chart", "20 seksione në 4 dimensione: çmimi, dogana, vlera, anomalitë."),
    "03_5_radar_partneret.html": ("Radar", "Gjermania, Turqia, Kina në 6 veti të shkallëzuara."),
    "03_6_heatmap_vend_seksion.png": ("Heatmap vend × seksion", "Çfarë importojmë nga secili prej 15 partnerëve."),
}


def shkruaj_indeksin() -> None:
    """reports/faza3/index.html: lidhjet drejt çdo figure që ekziston. Me GitHub Pages bëhet faqe publike."""
    from src.utils import FIGURAT_F3
    seksionet = [("statik", "1. Vizualizimi statik sipas tipeve të të dhënave"),
                 ("interaktiv", "2. Vizualizimi interaktiv"),
                 ("shumedimensional", "3. Të dhëna shumëdimensionale")]
    pjeset = []
    for dosja, titulli in seksionet:
        skedaret = sorted((FIGURAT_F3 / dosja).glob("0*.*"), key=lambda p: [int(n) for n in p.stem.split("_")[:2]])
        if not skedaret:
            continue
        rreshtat = "\n".join(
            f'<li><a href="{dosja}/{s.name}">{PERSHKRIMET.get(s.name, (s.stem, ""))[0]}</a>'
            f'<span>{PERSHKRIMET.get(s.name, ("", ""))[1]} ({s.suffix[1:].upper()})</span></li>' for s in skedaret)
        pjeset.append(f"<h2>{titulli}</h2>\n<ul>\n{rreshtat}\n</ul>")
    html = f"""<!DOCTYPE html>
<html lang="sq"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Importet e Kosovës 2025: vizualizimi (PVDH, Grupi 6)</title>
<style>
 body {{ font-family: system-ui, "Segoe UI", sans-serif; color: {TEKST}; max-width: 860px; margin: 48px auto; padding: 0 20px; line-height: 1.5; }}
 h1 {{ font-size: 26px; margin-bottom: 4px; }} h2 {{ font-size: 19px; margin-top: 36px; }} p.nen {{ color: {TEKST_2}; margin-top: 0; }}
 ul {{ list-style: none; padding: 0; }} li {{ padding: 10px 0; border-bottom: 1px solid {RRJETA}; }}
 a {{ color: {BLU}; font-weight: 600; text-decoration: none; }} a:hover {{ text-decoration: underline; }}
 li span {{ display: block; color: {TEKST_2}; font-size: 14px; }}
</style></head><body>
<h1>Importet e Kosovës 2025: vizualizimi i të dhënave</h1>
<p class="nen">PVDH, Grupi 6, faza 3. Burimi: <a href="https://dogana.rks-gov.net/OpenData/Index?id=4">Dogana e Kosovës, Open Data</a>;
254,615 deklarata pas pastrimit të fazës 2. Faqet HTML janë interaktive (hover, zoom, menu, klik).</p>
{chr(10).join(pjeset)}
</body></html>"""
    FIGURAT_F3.mkdir(parents=True, exist_ok=True)
    (FIGURAT_F3 / "index.html").write_text(html, encoding="utf-8")
    print("  -> index.html (lidhjet drejt të gjitha figurave)")


def mln(x: float) -> str:
    """Formati i shkurtër i eurove: 1,234.5 mln € → '1,234.5 mln €'."""
    return f"{x / 1e6:,.1f} mln €"
