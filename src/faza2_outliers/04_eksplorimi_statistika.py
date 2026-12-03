"""Hapi 4 (faza 2): eksplorimi i të dhënave dhe statistika përmbledhëse.

Bëhet mbi datasetin e pastruar (pa gabimet G1), sepse mesatarja dhe devijimi standard janë të
ndjeshme ndaj gabimeve (Java IX).

  1. Statistika përmbledhëse numerike: lokacioni (mesatarja, mesatarja e prerë, mediana),
     shpërndarja (range, varianca, devijimi std, IQR, MAD, CV), percentilet, forma (skewness, kurtosis)
  2. Skewness para dhe pas transformimit log, koeficienti i Pearson-it 3(x̄ − mediana)/s (Java X)
  3. Atributet kategorike: frekuenca dhe moda
  4. Përmbledhje sipas grupeve: kontinenti, blloku tregtar, seksioni HS, muaji, anomali/normal

Hyrja:  data/processed/faza2/importet_faza2.csv
Daljet: data/processed/faza2/f2_stat_*.csv; reports/faza2/04_*.png
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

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


def main():
    df = lexo_f2("importet_faza2.csv")
    print(f"Dataseti i pastruar: {len(df):,} rreshta, {df.shape[1]} kolona\n")

    ruaj(statistika_numerike(df).round(4), "f2_stat_numerike.csv", FAZA2)
    ruaj(skewness_log(df), "f2_stat_skewness.csv", FAZA2)
    ruaj(kategorike(df), "f2_stat_kategorike.csv", FAZA2)
    for emri, tab in sipas_grupeve(df).items():
        ruaj(tab, f"f2_stat_grupi_{emri}.csv", FAZA2)


if __name__ == "__main__":
    main()
