"""Hapi 4 (faza 2): eksplorimi i të dhënave, statistika përmbledhëse dhe analiza multivariante.

Bëhet mbi datasetin e pastruar (pa gabimet G1), sepse mesatarja dhe devijimi standard janë të
ndjeshme ndaj gabimeve (Java IX).

  1. Statistika përmbledhëse numerike: lokacioni (mesatarja, mesatarja e prerë, mediana),
     shpërndarja (range, varianca, devijimi std, IQR, MAD, CV), percentilet, forma (skewness, kurtosis)
  2. Skewness para dhe pas transformimit log, koeficienti i Pearson-it 3(x̄ − mediana)/s (Java X)
  3. Atributet kategorike: frekuenca dhe moda
  4. Përmbledhje sipas grupeve: kontinenti, blloku tregtar, seksioni HS, muaji, anomali/normal
  5. Multivariante: kovarianca, korrelacioni Pearson dhe Spearman, tabelat e kontigjencës me χ²
  6. Ngjashmëria e vendeve partnere: cosine, Jaccard, SMC, distancat L1, L2, L∞ (vetëm në konsolë)
  7. Grafikë: një grafik i thjeshtë për secilën metodë (lokacioni, skewness, kurtosis, boxplot/IQR,
     Pearson vs Spearman, matrica e korrelacionit, kontigjenca + χ², scatter me anomalitë, cosine)
Hyrja:  data/processed/faza2/importet_faza2.csv
Daljet: data/processed/faza2/f2_stat_*.csv; reports/faza2/04_*.png
"""
import sys
from pathlib import Path

import matplotlib
import matplotlib.colors
import matplotlib.font_manager
import matplotlib.ticker
import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial.distance import chebyshev, cityblock, euclidean

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import seaborn as sns  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.utils import FAZA2, lexo_f2, ruaj, ruaj_figuren  # noqa: E402

NUMERIKE = ["vlera", "netweight", "sasia", "taksa_doganes", "taksa_akcizes", "taksa_tvsh",
            "taksa_totale", "cmimi_per_kg", "norma_doganore", "norma_taksave"]
KATEGORIKE = ["kontinenti", "emri_seksionit", "intervali_doganor", "kategoria_vleres", "tremujori",
              "emri_vendit"]
LOG = ["log_vlera", "log_netweight", "log_taksa_doganes", "log_taksa_akcizes", "log_taksa_tvsh",
       "log_cmimi_per_kg"]
pd.set_option("display.width", 200)


def statistika_numerike(df: pd.DataFrame) -> pd.DataFrame:
    rreshta = []
    for v in NUMERIKE:
        x = df[v].dropna()
        q1, q3 = x.quantile([0.25, 0.75])
        rreshta.append({
            "variabla": v, "N": len(x),
            "mesatarja": x.mean(), "mesatarja_prere_10%": stats.trim_mean(x, 0.1), "mediana": x.median(),
            "min": x.min(), "max": x.max(), "range": x.max() - x.min(),
            "varianca": x.var(), "devijimi_std": x.std(), "CV": x.std() / x.mean() if x.mean() else np.nan,
            "Q1": q1, "Q3": q3, "IQR": q3 - q1, "MAD": (x - x.median()).abs().median(),
            "P1": x.quantile(0.01), "P5": x.quantile(0.05), "P95": x.quantile(0.95), "P99": x.quantile(0.99),
            "skewness": x.skew(), "kurtosis": x.kurt(),
            "skewness_pearson": 3 * (x.mean() - x.median()) / x.std(),
        })
    tab = pd.DataFrame(rreshta)
    print("1) Statistikat përmbledhëse (zgjedhje kolonash):")
    print(tab[["variabla", "N", "mesatarja", "mesatarja_prere_10%", "mediana", "devijimi_std", "IQR",
               "P99", "skewness"]].round(3).to_string(index=False))
    print("  -> Mesatarja është shumë mbi medianën te të gjitha shumat (€, kg): shpërndarje me bisht në\n"
          "     të djathtë. Mesatarja e prerë 10% dhe mediana janë përshkrues më të mirë të 'importit tipik'.\n")
    return tab


def skewness_log(df: pd.DataFrame) -> pd.DataFrame:
    baza = [v.replace("log_", "") for v in LOG]
    tab = pd.DataFrame({
        "variabla": baza,
        "skewness_origjinal": [df[v].skew() for v in baza],
        "skewness_log": [df[v].skew() for v in LOG],
        "kurtosis_origjinal": [df[v].kurt() for v in baza],
        "kurtosis_log": [df[v].kurt() for v in LOG],
    }).round(3)
    tab["interpretimi"] = np.select(
        [tab["skewness_log"].abs() < 0.5, tab["skewness_log"].abs() < 1],
        ["pothuajse simetrike", "skewness e moderuar"], "ende e shtrembër")
    print("2) Skewness para dhe pas log1p:")
    print(tab.to_string(index=False))
    print("  -> Akciza mbetet e shtrembër edhe pas log-ut, sepse 97% e rreshtave kanë akcizë 0 (pik në zero).\n")

    return tab


def kategorike(df: pd.DataFrame) -> pd.DataFrame:
    rreshta = []
    print("3) Atributet kategorike: moda dhe frekuenca")
    for k in KATEGORIKE:
        frek = df[k].value_counts()
        rreshta.append({"atributi": k, "vlera_unike": df[k].nunique(), "moda": frek.index[0],
                        "frekuenca_modes": int(frek.iloc[0]),
                        "perqindja_modes": round(frek.iloc[0] / len(df) * 100, 2)})
    tab = pd.DataFrame(rreshta)
    print(tab.to_string(index=False))
    print("  Frekuenca relative e kontinentit (% e rreshtave):")
    print((df["kontinenti"].value_counts(normalize=True) * 100).round(2).to_string(), "\n")
    return tab


def sipas_grupeve(df: pd.DataFrame) -> dict:
    df = df.assign(blloku=np.select([df["nga_BE"] == 1, df["nga_CEFTA"] == 1], ["BE", "CEFTA"], "Tjetër"))
    rezultate = {}
    for grupi in ["kontinenti", "blloku", "emri_seksionit", "muaji", "eshte_anomali"]:
        g = df.groupby(grupi).agg(
            rreshta=("vlera", "size"), vlera_totale_mln=("vlera", lambda s: s.sum() / 1e6),
            vlera_mesatare=("vlera", "mean"), vlera_mediane=("vlera", "median"),
            cmimi_kg_median=("cmimi_per_kg", "median"), norma_doganore_mes=("norma_doganore", "mean"),
            norma_taksave_mediane=("norma_taksave", "median"))
        g["pjesa_vleres_%"] = g["vlera_totale_mln"] / g["vlera_totale_mln"].sum() * 100
        g = g.sort_values("vlera_totale_mln", ascending=False) if grupi != "muaji" else g
        rezultate[grupi] = g.round(3).reset_index()
    print("4) Përmbledhje sipas bllokut tregtar:")
    print(rezultate["blloku"].to_string(index=False))
    print("  -> Importet nga BE dhe CEFTA paguajnë normë doganore shumë më të ulët (marrëveshjet MSA/CEFTA).")
    print("\n   Sipas seksionit HS (5 të parët sipas vlerës):")
    print(rezultate["emri_seksionit"].head(5).to_string(index=False))
    print("\n   Anomalitë reale kundrejt rreshtave normalë:")
    print(rezultate["eshte_anomali"].to_string(index=False), "\n")

    return rezultate


def multivariante(df: pd.DataFrame) -> dict:
    kov = df[LOG].cov()
    pearson = df[LOG].corr(method="pearson")
    baza = [v.replace("log_", "") for v in LOG]
    spearman = df[baza].corr(method="spearman")
    pearson_origjinal = df[baza].corr(method="pearson")
    print("5) Kovarianca (log):")
    print(kov.round(3).to_string())
    print("\n   Korrelacioni Pearson mbi vlerat origjinale kundrejt Spearman (rangjet):")
    rreshta = []
    for i, a in enumerate(baza):
        for b in baza[i + 1:]:
            rreshta.append({"çifti": f"{a} – {b}", "pearson_origjinal": pearson_origjinal.loc[a, b],
                            "pearson_log": pearson.loc[f"log_{a}", f"log_{b}"], "spearman": spearman.loc[a, b]})
    krah = pd.DataFrame(rreshta)
    krah["diferenca_pearson_spearman"] = krah["pearson_origjinal"] - krah["spearman"]
    krah = krah.round(3).sort_values("spearman", ascending=False)
    print(krah.to_string(index=False))
    # Çifti me korrelacionin më të lartë: vetëm trekëndëshi i sipërm, që të mos merret diagonalja (= 1)
    for emri, m in [("Pearson (log)", pearson), ("Spearman", spearman)]:
        siper = m.where(np.triu(np.ones(m.shape), k=1).astype(bool))
        cifti = siper.abs().stack().idxmax()
        print(f"   Çifti me korrelacionin më të lartë sipas {emri}: {cifti[0]} – {cifti[1]} "
              f"(r = {siper.loc[cifti]:.3f})")
    print("  -> Pearson mbi vlerat origjinale ndikohet nga disa pika ekstreme; Spearman (rangje) dhe Pearson\n"
          "     mbi log japin lidhje më të qëndrueshme, p.sh. vlera–pesha.\n")

    # Tabelat e kontigjencës dhe testi χ²
    tabelat = {}
    for a, b in [("kontinenti", "intervali_doganor"), ("intervali_doganor", "ka_akcize")]:
        ct = pd.crosstab(df[a], df[b])
        ct = ct[ct.sum(axis=1) >= 30]
        chi2, p, dof, _ = stats.chi2_contingency(ct)
        v_cramer = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
        print(f"   Kontigjenca {a} × {b}: χ² = {chi2:,.1f}, df = {dof}, p = {p:.3g}, Cramér's V = {v_cramer:.3f}")
        tabelat[f"{a}_x_{b}"] = ct.reset_index()
    print()

    # Kovarianca kundrejt korrelacionit: i njëjti drejtim (shenja), shkallë e ndryshme.
    # Kovarianca varet nga njësitë dhe diagonalja e saj është varianca; korrelacioni është
    # kovarianca e standardizuar, r = Cov(X, Y) / (s_X · s_Y), në [−1, 1] me diagonale 1.
    assert (np.sign(kov.round(6)) == np.sign(pearson.round(6))).all().all()
    print("   Kovarianca dhe korrelacioni (log) kanë të njëjtën shenjë për çdo çift; kovarianca nuk ka kufi\n"
          f"   (varianca e log_vlera = {kov.loc['log_vlera', 'log_vlera']:.2f}), korrelacioni është në [−1, 1].\n")
    return {"kovarianca": kov.round(4).reset_index(names="variabla"),
            "korrelacioni_krahasim": krah, **tabelat}


def ngjashmeria_vendeve(df: pd.DataFrame, n: int = 10) -> dict:
    top = df.groupby("emri_vendit")["vlera"].sum().nlargest(n).index
    d = df[df["emri_vendit"].isin(top)]

    # Cosine: vektori i vlerës sipas seksionit HS (si vektorët e dokumenteve, Java IX)
    profili = d.pivot_table(index="emri_vendit", columns="seksioni_hs", values="vlera", aggfunc="sum",
                            fill_value=0).loc[top]
    P = profili.values
    norma = np.linalg.norm(P, axis=1, keepdims=True)
    cosine = pd.DataFrame((P / norma) @ (P / norma).T, index=top, columns=top)

    # Jaccard dhe SMC: vektorë binarë "e importon / nuk e importon kodin HS4" (Java VIII)
    binare = pd.crosstab(d["emri_vendit"], d["kodi_hs4"]).gt(0).astype(int).loc[top]
    B = binare.values
    m11 = B @ B.T
    m00 = (1 - B) @ (1 - B).T
    m_bashkimi = B.shape[1] - m00
    jaccard = pd.DataFrame(m11 / m_bashkimi, index=top, columns=top)
    smc = pd.DataFrame((m11 + m00) / B.shape[1], index=top, columns=top)

    # Distancat Minkowski mbi pjesët (%) e seksioneve, për çiftet kryesore
    pjeset = profili.div(profili.sum(axis=1), axis=0) * 100
    rreshta = []
    for i, a in enumerate(top):
        for b in top[i + 1:]:
            rreshta.append({"vendi_1": a, "vendi_2": b, "cosine": cosine.loc[a, b], "jaccard": jaccard.loc[a, b],
                            "smc": smc.loc[a, b], "L1_manhattan": cityblock(pjeset.loc[a], pjeset.loc[b]),
                            "L2_euklidiane": euclidean(pjeset.loc[a], pjeset.loc[b]),
                            "Linf_chebyshev": chebyshev(pjeset.loc[a], pjeset.loc[b])})
    ciftet = pd.DataFrame(rreshta).round(3).sort_values("cosine", ascending=False)
    print(f"7) Ngjashmëria e {n} partnerëve kryesorë:")
    print("   Çiftet më të ngjashme dhe më pak të ngjashme sipas strukturës së importit (cosine):")
    print(pd.concat([ciftet.head(4), ciftet.tail(3)]).to_string(index=False))
    print(f"   Jaccard mesatar = {ciftet['jaccard'].mean():.3f}, SMC mesatar = {ciftet['smc'].mean():.3f}: SMC është\n"
          "   më i lartë sepse numëron edhe përputhjet 0–0: kodet HS4 që asnjëri nga dy vendet nuk i eksporton\n"
          f"   (nga {B.shape[1]} kode gjithsej). Për të dhëna të rralla binare, Jaccard është masa e duhur.\n")

    return {"cosine": cosine.round(3).reset_index(), "jaccard": jaccard.round(3).reset_index(),
            "smc": smc.round(3).reset_index(), "ciftet": ciftet}


# ---------------------------------------------------------------------------------------------
# GRAFIKËT: një grafik i thjeshtë për secilën metodë, në stilin e diagrameve shpjeguese
# (sfond i bardhë, boshte gri pa rrjetë, rrathë blu të çelët, outlier-at me të kuqe,
#  vlerat kryesore me shkronja të mëdha poshtë grafikut)
# ---------------------------------------------------------------------------------------------
BLU_C, BLU_E, GRI, ZI = "#e6f0fb", "#1f5fa8", "#808080", "#1a1a1a"
KUQ_C, KUQ_E = "#fbe3e3", "#a83232"
_FONTET = {f.name for f in matplotlib.font_manager.fontManager.ttflist}
plt.rcParams.update({"font.family": [f for f in ["Segoe UI", "Inter", "DejaVu Sans"] if f in _FONTET], "font.size": 12,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GRI, "axes.linewidth": 1.6, "axes.titleweight": "bold",
                     "axes.titlesize": 15, "axes.titlepad": 14, "xtick.color": "#555555",
                     "ytick.color": "#555555", "xtick.major.size": 0, "ytick.major.size": 0,
                     "xtick.minor.size": 0, "ytick.minor.size": 0, "savefig.facecolor": "white"})


def euro(x, _=None) -> str:
    if abs(x) >= 1e6:
        return f"{x / 1e6:g} mln"
    if abs(x) >= 1e3:
        return f"{x / 1e3:g} mijë"
    return f"{x:g}"


def pa_numra(ax) -> None:
    ax.set_xticks([])
    ax.set_yticks([])


def vlerat(ax, rreshta, y0: float = -0.10, hapi: float = 0.10) -> None:
    """Vlerat kryesore poshtë grafikut; rreshti i fundit me shkronja të trasha."""
    for i, t in enumerate(rreshta):
        ax.text(0.5, y0 - i * hapi, t, transform=ax.transAxes, ha="center", va="top", fontsize=15,
                color=ZI, fontweight="bold" if i == len(rreshta) - 1 else "normal")


def histogram(ax, x, bins, kuq=False) -> None:
    ax.hist(x, bins=bins, color=KUQ_C if kuq else BLU_C, edgecolor=KUQ_E if kuq else BLU_E, linewidth=0.8)


def g1_lokacioni(df: pd.DataFrame) -> None:
    x = df["vlera"]
    mes, prere, med = x.mean(), stats.trim_mean(x, 0.1), x.median()
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    ax.bar([0, 1, 2], [mes, prere, med], width=0.55, color=[KUQ_C, BLU_C, BLU_C],
           edgecolor=[KUQ_E, BLU_E, BLU_E], linewidth=1.6)
    ax.set_xticks([0, 1, 2], ["Mesatarja", "Mesatarja e prerë 10%", "Mediana"], fontsize=12, color=ZI)
    ax.set_yticks([])
    ax.text(0, mes * 0.5, "ngrihet nga\nimportet\ne mëdha", ha="center", va="center", color=KUQ_E, fontsize=12)
    ax.set_title("1. Lokacioni: sa është importi tipik?")
    vlerat(ax, [f"Mesatarja = {mes:,.0f} €", f"Mesatarja e prerë 10% = {prere:,.0f} €",
                f"Mediana = {med:,.0f} €"], y0=-0.12)
    ruaj_figuren(fig, "04_1_lokacioni_mesatarja_mediana.png")
    plt.close(fig)


def g2_skewness(df: pd.DataFrame) -> None:
    x = df["vlera"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 6))
    histogram(ax[0], x[x < x.quantile(0.99)], 50)
    pa_numra(ax[0])
    ax[0].set_title("2a. Vlera para log")
    ax[0].set_xlabel("vlera (€)  →", color=GRI)
    ax[0].annotate("bisht i gjatë djathtas", xy=(0.55, 0.06), xytext=(0.55, 0.35), textcoords="axes fraction",
                   xycoords="axes fraction", color=KUQ_E, ha="center", fontsize=12,
                   arrowprops={"arrowstyle": "->", "color": KUQ_E})
    vlerat(ax[0], [f"Skewness = {x.skew():.1f}"], y0=-0.12)
    histogram(ax[1], df["log_vlera"], 50)
    pa_numra(ax[1])
    ax[1].set_title("2b. Vlera pas log")
    ax[1].set_xlabel("log(1 + vlera)  →", color=GRI)
    vlerat(ax[1], [f"Skewness = {df['log_vlera'].skew():.2f}"], y0=-0.12)
    fig.tight_layout(w_pad=4)
    ruaj_figuren(fig, "04_2_skewness_para_pas_log.png")
    plt.close(fig)


def g3_kurtosis(df: pd.DataFrame) -> None:
    v = "cmimi_per_kg"
    x = df[v].dropna()
    lx = df[f"log_{v}"].dropna()
    fig, ax = plt.subplots(1, 2, figsize=(12, 6))
    histogram(ax[0], x[x < x.quantile(0.99)], 50)
    pa_numra(ax[0])
    ax[0].set_title("3a. Çmimi për kg para log")
    ax[0].set_xlabel("€/kg  →", color=GRI)
    vlerat(ax[0], [f"Kurtosis = {x.kurt():,.0f}"], y0=-0.12)
    n, kufijte, _ = ax[1].hist(lx, bins=50, color=BLU_C, edgecolor=BLU_E, linewidth=0.8)
    xx = np.linspace(lx.min(), lx.max(), 300)
    gjeresia = kufijte[1] - kufijte[0]
    ax[1].plot(xx, stats.norm.pdf(xx, lx.mean(), lx.std()) * len(lx) * gjeresia, color=ZI, linewidth=2.2)
    ax[1].text(0.97, 0.92, "— shpërndarja normale", transform=ax[1].transAxes, ha="right", fontsize=11, color=ZI)
    pa_numra(ax[1])
    ax[1].set_title("3b. Çmimi për kg pas log")
    ax[1].set_xlabel("log(1 + €/kg)  →", color=GRI)
    vlerat(ax[1], [f"Kurtosis = {lx.kurt():.2f}  (normalja = 0)"], y0=-0.12)
    fig.tight_layout(w_pad=4)
    ruaj_figuren(fig, "04_3_kurtosis.png")
    plt.close(fig)


def g4_boxplot(df: pd.DataFrame) -> None:
    d = df[df["vlera"] > 0]
    kont = d["kontinenti"].value_counts()
    kont = kont[kont >= 1000].index
    med = d[d["kontinenti"].isin(kont)].groupby("kontinenti")["vlera"].median().sort_values(ascending=False)
    rendi = med.index.tolist()
    fig, ax = plt.subplots(figsize=(9, 6.5))
    ax.boxplot([np.log10(d.loc[d["kontinenti"] == k, "vlera"]) for k in rendi], showfliers=False, widths=0.5,
               patch_artist=True, boxprops={"facecolor": BLU_C, "edgecolor": BLU_E, "linewidth": 1.6},
               medianprops={"color": ZI, "linewidth": 2.4}, whiskerprops={"color": GRI, "linewidth": 1.4},
               capprops={"color": GRI, "linewidth": 1.4})
    ax.set_xticks(range(1, len(rendi) + 1), [k.replace("Amerikë e ", "Am. e ") for k in rendi], color=ZI)
    ax.yaxis.set_major_locator(matplotlib.ticker.FixedLocator([0, 2, 4, 6]))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: euro(10 ** v) + " €"))
    ax.set_title("4. Boxplot (Q1, mediana, Q3, IQR) sipas kontinentit")
    vlerat(ax, ["Kutia = 50% e mesme e deklaratave (IQR)",
                f"Mediana: {rendi[0]} {med.iloc[0]:,.0f} €  ·  {rendi[-1]} {med.iloc[-1]:,.0f} €"], y0=-0.12)
    ruaj_figuren(fig, "04_4_boxplot_iqr_kontinentet.png")
    plt.close(fig)


def g5_pearson_spearman(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(1, 2, figsize=(12, 6.3))
    # a) vlera – pesha (shkallë log, që të shihen pikat)
    d = df[(df["vlera"] > 0) & (df["netweight"] > 0)].sample(400, random_state=1)
    lx, ly = np.log10(d["netweight"]), np.log10(d["vlera"])
    ax[0].scatter(lx, ly, s=34, color=BLU_C, edgecolor=BLU_E, linewidth=0.9)
    k, b = np.polyfit(lx, ly, 1)
    xx = np.array([lx.min(), lx.max()])
    ax[0].plot(xx, k * xx + b, "--", color=GRI, linewidth=2)
    pa_numra(ax[0])
    ax[0].set_title("5a. Vlera – Pesha")
    ax[0].set_xlabel("pesha (shkallë log)  →", color=GRI)
    ax[0].set_ylabel("vlera (shkallë log)  →", color=GRI)
    vlerat(ax[0], [f"Pearson = {df['vlera'].corr(df['netweight']):.2f}",
                   f"Spearman = {df['vlera'].corr(df['netweight'], method='spearman'):.2f}"], y0=-0.12)
    # b) akciza – TVSH: pak ngarkesa të mëdha (outlier) e krijojnë Pearson-in e lartë
    p = df["taksa_akcizes"].corr(df["taksa_tvsh"])
    s = df["taksa_akcizes"].corr(df["taksa_tvsh"], method="spearman")
    ekstreme = df.nlargest(12, "taksa_akcizes")
    tjera = df[df["taksa_akcizes"] < df["taksa_akcizes"].quantile(0.995)].sample(400, random_state=1)
    ax[1].scatter(tjera["taksa_tvsh"], tjera["taksa_akcizes"], s=34, color=BLU_C, edgecolor=BLU_E, linewidth=0.9)
    ax[1].scatter(ekstreme["taksa_tvsh"], ekstreme["taksa_akcizes"], s=60, color=KUQ_C, edgecolor=KUQ_E,
                  linewidth=1.2)
    m = ekstreme.loc[ekstreme["taksa_akcizes"].idxmax()]
    ax[1].text(m["taksa_tvsh"], m["taksa_akcizes"] * 1.04, "outlier: cigare, karburante", color=KUQ_E,
               ha="right", va="bottom", fontsize=12)
    k, b = np.polyfit(df["taksa_tvsh"], df["taksa_akcizes"], 1)
    xx = np.array([0, df["taksa_tvsh"].max() * 0.8])
    ax[1].plot(xx, k * xx + b, "--", color=GRI, linewidth=2)
    ax[1].set_xlim(left=-df["taksa_tvsh"].max() * 0.03)
    ax[1].set_ylim(bottom=-ekstreme["taksa_akcizes"].max() * 0.03, top=ekstreme["taksa_akcizes"].max() * 1.15)
    pa_numra(ax[1])
    ax[1].set_title("5b. Akciza – TVSH")
    ax[1].set_xlabel("TVSH (€)  →", color=GRI)
    ax[1].set_ylabel("akciza (€)  →", color=GRI)
    vlerat(ax[1], [f"Pearson = {p:.2f}", f"Spearman = {s:.2f}"], y0=-0.12)
    fig.tight_layout(w_pad=4)
    ruaj_figuren(fig, "04_5_pearson_kundrejt_spearman.png")
    plt.close(fig)


def heatmap(ax, matrica, cmap, vmin) -> None:
    sns.heatmap(matrica, annot=True, fmt=".2f", cmap=cmap, vmin=vmin, vmax=1, square=True, linewidths=3,
                linecolor="white", cbar=False, annot_kws={"size": 14}, ax=ax)
    ax.tick_params(axis="y", rotation=0)
    ax.set_xlabel("")
    ax.set_ylabel("")


def g6_korrelacioni(df: pd.DataFrame) -> None:
    emrat = {"vlera": "Vlera", "netweight": "Pesha", "taksa_totale": "Taksa", "cmimi_per_kg": "Çmimi/kg"}
    kor = df[list(emrat)].corr(method="spearman").rename(index=emrat, columns=emrat)
    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    heatmap(ax, kor, matplotlib.colors.LinearSegmentedColormap.from_list(
        "blu_kuq", ["#3f78bd", "#ffffff", "#c25757"]), -1)
    ax.set_title("6. Matrica e korrelacionit (Spearman)")
    vlerat(ax, [f"Vlera – Pesha = {kor.loc['Vlera', 'Pesha']:.2f}  (rriten bashkë)",
                f"Pesha – Çmimi/kg = {kor.loc['Pesha', 'Çmimi/kg']:.2f}"], y0=-0.10)
    ruaj_figuren(fig, "04_6_matrica_korrelacionit.png")
    plt.close(fig)


def g7_kontigjenca(df: pd.DataFrame) -> None:
    kont = df["kontinenti"].value_counts()
    kont = kont[kont >= 1000].index
    d = df[df["kontinenti"].isin(kont)]
    rendi_int = ["0%", "0-5%", "5-10%", ">10%"]
    ct = pd.crosstab(d["kontinenti"], d["intervali_doganor"])[rendi_int]
    chi2, p, _, _ = stats.chi2_contingency(ct)
    v = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
    pj = ct.div(ct.sum(axis=1), axis=0).mul(100).sort_values("0%")
    ngjyrat = ["#ffffff", "#e6f0fb", "#9fc3ea", "#1f5fa8"]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    majtas = np.zeros(len(pj))
    for k, c in zip(rendi_int, ngjyrat):
        ax.barh(pj.index, pj[k], left=majtas, color=c, edgecolor=BLU_E, linewidth=1.2, height=0.6,
                label=f"doganë {k}")
        for i, val in enumerate(pj[k]):
            if val >= 8:
                ax.text(majtas[i] + val / 2, i, f"{val:.0f}%", ha="center", va="center", fontsize=11,
                        color="white" if c == BLU_E else ZI)
        majtas += pj[k].values
    ax.set_xticks([])
    ax.tick_params(axis="y", labelcolor=ZI)
    ax.set_xlim(0, 100)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, fontsize=11)
    ax.set_title("7. Kontigjenca: kontinenti × norma doganore", pad=36)
    vlerat(ax, [f"χ² = {chi2:,.0f},  p ≈ 0", f"Cramér's V = {v:.2f}  (lidhje mesatare)"], y0=-0.06)
    ruaj_figuren(fig, "04_7_kontigjenca_chi2.png")
    plt.close(fig)


def g8_scatter(df: pd.DataFrame, n: int = 4000) -> None:
    d = df[(df["vlera"] > 0) & (df["netweight"] > 0)]
    normale = d[d["eshte_anomali"] == 0].sample(n, random_state=42)
    anomali = d[d["eshte_anomali"] == 1]
    fig, ax = plt.subplots(figsize=(8.5, 7))
    ax.scatter(np.log10(normale["netweight"]), np.log10(normale["vlera"]), s=16, color=BLU_C, edgecolor=BLU_E,
               linewidth=0.7)
    ax.scatter(np.log10(anomali["netweight"]), np.log10(anomali["vlera"]), s=16, color=KUQ_C, edgecolor=KUQ_E,
               linewidth=0.7)
    ax.text(0.03, 0.97, "● anomali", transform=ax.transAxes, color=KUQ_E, fontsize=13, va="top")
    ax.text(0.03, 0.91, "● import normal", transform=ax.transAxes, color=BLU_E, fontsize=13, va="top")
    pa_numra(ax)
    ax.set_title("8. Scatter multivariant: vlera – pesha")
    ax.set_xlabel("pesha (shkallë log)  →", color=GRI)
    ax.set_ylabel("vlera (shkallë log)  →", color=GRI)
    vlerat(ax, [f"Import normal: mostër {n:,}", f"Anomali = {len(anomali):,}"], y0=-0.10, hapi=0.08)
    ruaj_figuren(fig, "04_8_scatter_anomalite.png")
    plt.close(fig)


def g9_cosine(df: pd.DataFrame, n: int = 6) -> None:
    top = df.groupby("emri_vendit")["vlera"].sum().nlargest(n).index
    profili = df[df["emri_vendit"].isin(top)].pivot_table(index="emri_vendit", columns="seksioni_hs",
                                                          values="vlera", aggfunc="sum", fill_value=0).loc[top]
    P = profili.values / np.linalg.norm(profili.values, axis=1, keepdims=True)
    emrat = [e.replace("Maqedonia E Veriut", "Maqedonia V.") for e in top]
    cos = pd.DataFrame(P @ P.T, index=emrat, columns=emrat)
    fig, ax = plt.subplots(figsize=(8, 8))
    heatmap(ax, cos, "Blues", 0)
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    ax.set_title("9. Ngjashmëria cosine e partnerëve")
    i, j = np.unravel_index(np.argmax(np.where(np.eye(n), -1, cos.values)), cos.shape)
    a, b = np.unravel_index(np.argmin(cos.values), cos.shape)
    vlerat(ax, [f"{emrat[a]} – {emrat[b]} = {cos.iloc[a, b]:.2f}  (mallra të ndryshme)",
                f"{emrat[i]} – {emrat[j]} = {cos.iloc[i, j]:.2f}  (të dyja: karburante)"], y0=-0.20, hapi=0.08)
    ruaj_figuren(fig, "04_9_ngjashmeria_cosine.png")
    plt.close(fig)


def g10_histogramet_kde(df: pd.DataFrame) -> None:
    # Histogram me KDE (Kernel Density Estimation): vija tregon formën e shpërndarjes
    emrat = {"log_vlera": "Vlera", "log_netweight": "Pesha", "log_taksa_tvsh": "TVSH",
             "log_cmimi_per_kg": "Çmimi/kg"}
    fig, ax = plt.subplots(2, 2, figsize=(12, 10))
    for a, (v, emri) in zip(ax.ravel(), emrat.items()):
        sns.histplot(df[v], bins=40, kde=True, color=BLU_E, facecolor=BLU_C, edgecolor=BLU_E, linewidth=0.8,
                     line_kws={"linewidth": 2.5}, ax=a)
        pa_numra(a)
        a.set_title(f"{emri} (log)")
        a.set_xlabel("")
        a.set_ylabel("Frekuenca", color=GRI)
        vlerat(a, [f"Skewness = {df[v].skew():.2f}   Kurtosis = {df[v].kurt():.2f}"], y0=-0.06)
    fig.suptitle("10. Histogramet me KDE (pas log)", fontweight="bold", fontsize=16)
    fig.tight_layout(h_pad=4, w_pad=3)
    ruaj_figuren(fig, "04_10_histogramet_kde.png")
    plt.close(fig)


def g11_kovarianca_korrelacioni(df: pd.DataFrame) -> None:
    # Kovarianca: Cov(X, Y) = Σ(Xi − X̄)(Yi − Ȳ) / (n − 1), pa kufi, diagonalja = varianca.
    # Korrelacioni: r = Cov(X, Y) / (sX · sY), në [−1, 1], diagonalja = 1.
    emrat = {"log_vlera": "Vlera", "log_netweight": "Pesha", "log_taksa_tvsh": "TVSH",
             "log_cmimi_per_kg": "Çmimi/kg"}
    d = df[list(emrat)].rename(columns=emrat)
    kov, kor = d.cov(), d.corr(method="pearson")
    ngjyrat = matplotlib.colors.LinearSegmentedColormap.from_list("blu_kuq", ["#3f78bd", "#ffffff", "#c25757"])
    fig, ax = plt.subplots(1, 2, figsize=(14, 7.5))
    m = kov.abs().max().max()
    for a, mat, kufi in [(ax[0], kov, m), (ax[1], kor, 1)]:
        sns.heatmap(mat, annot=True, fmt=".2f", cmap=ngjyrat, vmin=-kufi, vmax=kufi, square=True, linewidths=3,
                    linecolor="white", cbar=False, annot_kws={"size": 14}, ax=a)
        a.tick_params(axis="y", rotation=0)
    ax[0].set_title("11a. Kovarianca (log)")
    ax[1].set_title("11b. Korrelacioni Pearson (log)")
    vlerat(ax[0], ["Diagonalja = varianca", "Pa kufi, varet nga njësitë"], y0=-0.08)
    vlerat(ax[1], ["Diagonalja = 1", "Gjithmonë nga −1 deri +1"], y0=-0.08)
    fig.tight_layout(w_pad=5)
    ruaj_figuren(fig, "04_11_kovarianca_korrelacioni.png")
    plt.close(fig)


def grafiket(df: pd.DataFrame) -> None:
    print("Grafikët (një për secilën metodë):")
    for f in [g1_lokacioni, g2_skewness, g3_kurtosis, g4_boxplot, g5_pearson_spearman, g6_korrelacioni,
              g7_kontigjenca, g8_scatter, g9_cosine, g10_histogramet_kde,
              g11_kovarianca_korrelacioni]:
        f(df)


def main():
    df = lexo_f2("importet_faza2.csv")
    print(f"Dataseti i pastruar: {len(df):,} rreshta, {df.shape[1]} kolona\n")

    ruaj(statistika_numerike(df).round(4), "f2_stat_numerike.csv", FAZA2)
    ruaj(skewness_log(df), "f2_stat_skewness.csv", FAZA2)
    ruaj(kategorike(df), "f2_stat_kategorike.csv", FAZA2)
    for emri, tab in sipas_grupeve(df).items():
        ruaj(tab, f"f2_stat_grupi_{emri}.csv", FAZA2)
    for emri, tab in multivariante(df).items():
        ruaj(tab, f"f2_stat_{emri}.csv", FAZA2)
    for emri, tab in ngjashmeria_vendeve(df).items():
        ruaj(tab, f"f2_stat_vendet_{emri}.csv", FAZA2)
    grafiket(df)


if __name__ == "__main__":
    main()
