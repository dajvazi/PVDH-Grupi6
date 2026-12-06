"""Hapi 4 (faza 2): eksplorimi i të dhënave, statistika përmbledhëse dhe analiza multivariante.

Bëhet mbi datasetin e pastruar (pa gabimet G1), sepse mesatarja dhe devijimi standard janë të
ndjeshme ndaj gabimeve (Java IX).

  1. Statistika përmbledhëse numerike: lokacioni (mesatarja, mesatarja e prerë, mediana),
     shpërndarja (range, varianca, devijimi std, IQR, MAD, CV), percentilet, forma (skewness, kurtosis)
  2. Skewness para dhe pas transformimit log, koeficienti i Pearson-it 3(x̄ − mediana)/s (Java X)
  3. Atributet kategorike: frekuenca dhe moda
  4. Përmbledhje sipas grupeve: kontinenti, blloku tregtar, seksioni HS, muaji, anomali/normal
  5. Multivariante: kovarianca, korrelacioni Pearson dhe Spearman, tabelat e kontigjencës me χ²
  6. Matrica e grafikëve të shpërndarjes (scatter matrix) për 4 vetitë kryesore, normal kundrejt anomalisë
  7. Ngjashmëria e vendeve partnere: cosine (struktura e importit sipas seksionit HS),
     Jaccard dhe SMC (bashkësia e produkteve HS4), distancat L1, L2, L∞ (Java VIII–IX)

Hyrja:  data/processed/faza2/importet_faza2.csv
Daljet: data/processed/faza2/f2_stat_*.csv; reports/faza2/04_*.png
"""
import sys
from pathlib import Path

import matplotlib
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

    fig, ax = plt.subplots(figsize=(9, 4))
    x = np.arange(len(baza))
    ax.bar(x - 0.2, tab["skewness_origjinal"].clip(upper=130), 0.4, label="origjinale", color="#C44E52")
    ax.bar(x + 0.2, tab["skewness_log"], 0.4, label="log1p", color="#55A868")
    ax.set_yscale("symlog")
    ax.set_xticks(x, baza, rotation=20)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("skewness (shkallë symlog)")
    ax.set_title("Skewness para dhe pas transformimit logaritmik")
    ax.legend()
    ruaj_figuren(fig, "04_skewness_para_pas_log.png")
    plt.close(fig)

    # Histogramet me KDE (Kernel Density Estimation): forma e shpërndarjes për çdo variabël
    fig, ax = plt.subplots(2, 3, figsize=(15, 8))
    for a, v, rr in zip(ax.ravel(), LOG, tab.itertuples()):
        sns.histplot(df[v], bins=40, kde=True, color="steelblue", ax=a)
        a.set_title(f"{v}\nskewness {rr.skewness_origjinal:.1f} → {rr.skewness_log:.2f}, "
                    f"kurtosis {rr.kurtosis_log:.2f}")
        a.set_xlabel("")
        a.set_ylabel("Frekuenca")
    fig.suptitle("Histogramet me KDE pas transformimit log1p (në titull: skewness origjinal → log)", y=1.01)
    fig.tight_layout()
    ruaj_figuren(fig, "04_histogramet_kde.png")
    plt.close(fig)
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

    fig, ax = plt.subplots(figsize=(10, 4.5))
    rendi = df.groupby("kontinenti")["log_vlera"].median().sort_values(ascending=False).index
    rendi = [k for k in rendi if (df["kontinenti"] == k).sum() >= 30]
    sns.boxplot(data=df[df["kontinenti"].isin(rendi)], x="kontinenti", y="log_vlera", order=rendi,
                fliersize=1, ax=ax, color="#8DA0CB")
    ax.set_ylabel("log(1 + vlera €)")
    ax.set_xlabel("")
    ax.set_title("Shpërndarja e vlerës së deklaratës sipas kontinentit (kontinente me ≥ 30 rreshta)")
    ruaj_figuren(fig, "04_boxplot_kontinentet.png")
    plt.close(fig)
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

    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    sns.heatmap(pearson_origjinal, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, ax=ax[0])
    ax[0].set_title("Pearson mbi vlerat origjinale")
    sns.heatmap(spearman, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, ax=ax[1])
    ax[1].set_title("Spearman (rangjet): robust ndaj outlier-ave")
    fig.tight_layout()
    
    # Kovarianca kundrejt korrelacionit: i njëjti drejtim (shenja), shkallë e ndryshme.
    # Kovarianca varet nga njësitë dhe diagonalja e saj është varianca; korrelacioni është
    # kovarianca e standardizuar, r = Cov(X, Y) / (s_X · s_Y), në [−1, 1] me diagonale 1.
    assert (np.sign(kov.round(6)) == np.sign(pearson.round(6))).all().all()
    print("   Kovarianca dhe korrelacioni (log) kanë të njëjtën shenjë për çdo çift; kovarianca nuk ka kufi\n"
          f"   (varianca e log_vlera = {kov.loc['log_vlera', 'log_vlera']:.2f}), korrelacioni është në [−1, 1].\n")
    fig, ax = plt.subplots(1, 2, figsize=(14, 5.5))
    sns.heatmap(kov, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax[0])
    ax[0].set_title("Kovarianca (log): diagonalja = varianca, pa kufi")
    sns.heatmap(pearson, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, ax=ax[1])
    ax[1].set_title("Korrelacioni Pearson (log): i standardizuar në [−1, 1]")
    fig.tight_layout()
    ruaj_figuren(fig, "04_kovarianca_korrelacioni.png")
    plt.close(fig)
    
    return {"kovarianca": kov.round(4).reset_index(names="variabla"),
            "korrelacioni_krahasim": krah, **tabelat}


def matrica_scatter(df: pd.DataFrame, n: int = 6000) -> None:
    """Vizualizim multivariant: çdo çift vetish (log) në një grafik, me anomalitë reale të theksuara."""
    vetite = ["log_vlera", "log_netweight", "log_taksa_tvsh", "log_cmimi_per_kg"]
    normale = df[df["eshte_anomali"] == 0].sample(n, random_state=42)
    d = pd.concat([normale, df[df["eshte_anomali"] == 1]])[vetite + ["eshte_anomali"]].dropna()
    d["eshte_anomali"] = d["eshte_anomali"].map({0: "normal (mostër)", 1: "anomali reale"})
    g = sns.pairplot(d, vars=vetite, hue="eshte_anomali", corner=True, diag_kind="kde",
                     palette={"normal (mostër)": "#8C8C8C", "anomali reale": "#DD8452"},
                     plot_kws={"s": 6, "alpha": 0.5, "linewidth": 0}, height=2.4)
    g.figure.suptitle("Matrica e grafikëve të shpërndarjes (log): normal kundrejt anomalive reale", y=1.02)
    ruaj_figuren(g.figure, "04_matrica_scatter.png")
    plt.close(g.figure)
    print(f"6) Matrica scatter: {len(normale):,} rreshta normalë (mostër) dhe "
          f"{(df['eshte_anomali'] == 1).sum():,} anomali reale.\n")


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

    fig, ax = plt.subplots(1, 2, figsize=(15, 6))
    sns.heatmap(cosine, annot=True, fmt=".2f", cmap="viridis", vmin=0, vmax=1, ax=ax[0])
    ax[0].set_title("Cosine: struktura e importit sipas seksionit HS")
    sns.heatmap(jaccard, annot=True, fmt=".2f", cmap="viridis", vmin=0, vmax=1, ax=ax[1])
    ax[1].set_title("Jaccard: bashkësia e produkteve HS4 të importuara")
    for a in ax:
        a.set_xlabel("")
        a.set_ylabel("")
    fig.tight_layout()
    ruaj_figuren(fig, "04_ngjashmeria_vendeve.png")
    plt.close(fig)
    return {"cosine": cosine.round(3).reset_index(), "jaccard": jaccard.round(3).reset_index(),
            "smc": smc.round(3).reset_index(), "ciftet": ciftet}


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
    matrica_scatter(df)
    for emri, tab in ngjashmeria_vendeve(df).items():
        ruaj(tab, f"f2_stat_vendet_{emri}.csv", FAZA2)


if __name__ == "__main__":
    main()
