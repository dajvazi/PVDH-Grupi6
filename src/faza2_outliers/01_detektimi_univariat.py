"""Hapi 1 (faza 2): detektimi univariat i përjashtuesve (outliers).

Metodat (Java VI–VII):
  - z-score |z| > 3 mbi vlerat origjinale dhe mbi log1p (efekti i skewness)
  - IQR (rregulli i Tukey-t, 1.5·IQR) mbi vlerat origjinale dhe mbi log1p
  - z-score i modifikuar (mediana + MAD) |Mz| > 3.5, metodë robuste
  - Testi i Grubbs-it (iterativ, α = 0.05), i verifikuar me shembullin nga ligjërata
  - Anomali kontekstuale: çmimi për kg krahasohet vetëm me mallrat e të njëjtit kod HS4

Hyrja:  data/processed/importet_final.csv
Daljet: data/processed/faza2/f2_univariat_krahasimi.csv, f2_grubbs_*.csv, f2_flamujt_univariat.csv
        reports/faza2/01_skewness_dhe_zscore.png, 01_kontekstual_cmimi.png
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.utils import FAZA2, lexo, ruaj, ruaj_figuren  # noqa: E402

VARIABLAT = ["vlera", "netweight", "cmimi_per_kg", "norma_taksave"]
PRAGU_Z = 3.0
PRAGU_MZ = 3.5          # Iglewicz & Hoaglin (1993)
MIN_GRUPI = 10          # madhësia minimale e grupit HS4 për analizën kontekstuale


# ---------------------------------------------------------------- metodat
def z_score(x: pd.Series) -> pd.Series:
    return (x - x.mean()) / x.std()


def z_modifikuar(x: pd.Series) -> pd.Series:
    """Mz = 0.6745·(x − mediana) / MAD. Mediana dhe MAD nuk ndikohen nga vetë outlier-at."""
    mad = (x - x.median()).abs().median()
    if mad == 0:
        return pd.Series(0.0, index=x.index)
    return 0.6745 * (x - x.median()) / mad


def iqr_flamuri(x: pd.Series, k: float = 1.5) -> pd.Series:
    q1, q3 = x.quantile([0.25, 0.75])
    iqr = q3 - q1
    return (x < q1 - k * iqr) | (x > q3 + k * iqr)


def grubbs_iterativ(x, alpha: float = 0.05):
    """Testi i Grubbs-it: gjen një outlier në çdo hap, e largon dhe përsërit (H0: s'ka outlier).

    G = max|Xi − X̄| / s ;  Gcrit = (N−1)/√N · √( t² / (N − 2 + t²) ),  t = t_{α/(2N), N−2}
    Kthen indekset (pozicionet) e outlier-ave dhe tabelën e hapave.
    """
    x = np.asarray(x, dtype=float)
    pozicionet = np.arange(len(x))
    outliers, hapat = [], []
    while len(x) >= 3:
        n = len(x)
        mesatarja, s = x.mean(), x.std(ddof=1)
        if s == 0:
            break
        i = int(np.argmax(np.abs(x - mesatarja)))
        g = abs(x[i] - mesatarja) / s
        t = stats.t.ppf(1 - alpha / (2 * n), n - 2)
        g_krit = (n - 1) / np.sqrt(n) * np.sqrt(t ** 2 / (n - 2 + t ** 2))
        hapat.append({"N": n, "vlera_e_dyshuar": x[i], "mesatarja": mesatarja, "s": s,
                      "G": g, "G_krit": g_krit, "outlier": g > g_krit})
        if g <= g_krit:
            break
        outliers.append(pozicionet[i])
        x = np.delete(x, i)
        pozicionet = np.delete(pozicionet, i)
    return outliers, pd.DataFrame(hapat)


def verifiko_grubbs():
    """Shembulli nga ligjërata (Java VII, slajdi 7): 45 ms duhet të dalë outlier, G = 2.77 > 2.29."""
    kohet = [12, 14, 15, 15, 16, 17, 18, 18, 19, 45]
    out, hapat = grubbs_iterativ(kohet)
    print("Verifikimi i Grubbs-it me shembullin e ligjëratës (kohët e serverit, ms):")
    print(hapat.round(3).to_string(index=False))
    assert out == [9] and abs(hapat.loc[0, "G"] - 2.77) < 0.01 and abs(hapat.loc[0, "G_krit"] - 2.29) < 0.01
    z_max = (10 - 1) / np.sqrt(10)
    print(f"  Kufiri |z| ≤ (N−1)/√N = {z_max:.2f} për N = 10: rregulli |z| > 3 nuk e gjen kurrë 45-shin, "
          "Grubbs po.\n")


# ---------------------------------------------------------------- analiza
def krahaso_metodat(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    flamujt = pd.DataFrame(index=df.index)
    rreshtat = []
    for v in VARIABLAT:
        x, lx = df[v], np.log1p(df[v])
        metodat = {
            "z_origjinal": z_score(x).abs() > PRAGU_Z,
            "z_log": z_score(lx).abs() > PRAGU_Z,
            "iqr_origjinal": iqr_flamuri(x),
            "iqr_log": iqr_flamuri(lx),
            "mz_log": z_modifikuar(lx).abs() > PRAGU_MZ,
        }
        rresht = {"variabla": v, "skewness": round(x.skew(), 2), "skewness_log": round(lx.skew(), 2)}
        for emri, f in metodat.items():
            rresht[emri] = int(f.sum())
            flamujt[f"{emri}_{v}"] = f.astype(int)
        rreshtat.append(rresht)
    tabela = pd.DataFrame(rreshtat)
    print("Numri i outlier-ave sipas metodës (254,861 rreshta):")
    print(tabela.to_string(index=False))
    print("  -> Mbi vlerat origjinale (skewness e lartë) metodat shënojnë dhjetëra mijëra 'outlier-a';\n"
          "     pas log1p shpërndarja afrohet asaj normale dhe numri bie ndjeshëm.\n")
    return tabela, flamujt


def grubbs_te_dhenat(df: pd.DataFrame) -> None:
    # (a) Vlera totale mujore e importeve (N = 12)
    mujore = df.groupby("muaji")["vlera"].sum() / 1e6
    out, hapat = grubbs_iterativ(mujore.values)
    print("Grubbs: vlera totale mujore (mln €), N = 12:")
    print(hapat.round(3).to_string(index=False))
    print("  Muajt outlier:", [int(mujore.index[i]) for i in out] or "asnjë", "\n")
    ruaj(hapat.round(4), "f2_grubbs_mujore.csv", FAZA2)

    # (b) log i vlerës vjetore sipas vendit të origjinës
    vendet = df.groupby("emri_vendit")["vlera"].sum()
    log_v = np.log10(vendet)
    out, hapat = grubbs_iterativ(log_v.values)
    print(f"Grubbs: log10(vlera vjetore) sipas vendit, N = {len(vendet)}:")
    print(hapat.round(3).to_string(index=False))
    print("  Vendet outlier:", [vendet.index[i] for i in out] or "asnjë", "\n")
    ruaj(hapat.round(4), "f2_grubbs_vendet.csv", FAZA2)


def kontekstual(df: pd.DataFrame, flamujt: pd.DataFrame) -> None:
    """Anomali kontekstuale (Java VI): atributi kontekstual = kodi HS4, atributi i sjelljes = log(çmimi/kg).

    Një çmim prej 50 €/kg është normal për telefona, por shumë i lartë për çimento.
    """
    # Përdoret ln(çmimi), jo log1p: log1p i shtyp çmimet nën 1 €/kg afër zeros (log1p(0.01) ≈ log1p(0.1) ≈ 0),
    # kështu çmimet shumë të ulëta (nënvlerësimi) do të fshiheshin. Çmimi është gjithmonë > 0.
    lx = np.log(df["cmimi_per_kg"])
    madhesia = df.groupby("kodi_hs4")["kodi_hs4"].transform("size")
    ka_kontekst = madhesia >= MIN_GRUPI

    mz = lx.groupby(df["kodi_hs4"]).transform(z_modifikuar)
    flamujt["mz_kontekstual_cmimi"] = (ka_kontekst & (mz.abs() > PRAGU_MZ)).astype(int)
    flamujt["mz_kontekstual_vlera"] = mz.where(ka_kontekst, 0).round(3)

    # Grubbs brenda çdo grupi HS4
    g_flamuri = pd.Series(0, index=df.index)
    for _, grupi in lx[ka_kontekst].groupby(df.loc[ka_kontekst, "kodi_hs4"]):
        out, _ = grubbs_iterativ(grupi.values)
        g_flamuri.loc[grupi.index[out]] = 1
    flamujt["grubbs_kontekstual_cmimi"] = g_flamuri

    globale = int(flamujt["mz_log_cmimi_per_kg"].sum())
    print(f"Anomali kontekstuale të çmimit/kg (brenda HS4, grupe me ≥ {MIN_GRUPI} rreshta):")
    print(f"  z-score i modifikuar |Mz| > {PRAGU_MZ}: {flamujt['mz_kontekstual_cmimi'].sum():,}")
    print(f"  Grubbs iterativ (α = 0.05):          {g_flamuri.sum():,}")
    print(f"  Krahasim: Mz global pa kontekst:      {globale:,}")
    both = ((flamujt["mz_kontekstual_cmimi"] == 1) & (g_flamuri == 1)).sum()
    print(f"  Të shënuara nga të dyja metodat:      {both:,}\n")

    # Figura: një shembull i qartë kontekstual (çmimi i njëjtë, kuptim i ndryshëm)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    shembuj = df["kodi_hs4"].value_counts().index[:8]
    te_dhena = [lx[df["kodi_hs4"] == k] for k in shembuj]
    ax.boxplot(te_dhena, whis=(0.5, 99.5), flierprops={"markersize": 2, "alpha": 0.4})
    ax.set_xticks(range(1, len(shembuj) + 1), [f"HS {k}" for k in shembuj])
    ax.set_ylabel("ln(çmimi për kg)")
    ax.set_title("Çmimi për kg sipas kodit HS4: secili mall ka 'normalen' e vet (kontekstin)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ruaj_figuren(fig, "01_kontekstual_cmimi.png")
    plt.close(fig)


def figura_skewness(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    x, lx = df["vlera"], np.log1p(df["vlera"])
    pragu = x.mean() + PRAGU_Z * x.std()
    ax[0].hist(x.clip(upper=x.quantile(0.995)), bins=80, color="#4C72B0")
    ax[0].set_title(f"Vlera (€): skewness = {x.skew():.1f}\n(prerë te percentili 99.5 për lexueshmëri)")
    ax[0].set_xlabel("€")
    ax[1].hist(lx, bins=80, color="#55A868")
    for z in (-PRAGU_Z, PRAGU_Z):
        ax[1].axvline(lx.mean() + z * lx.std(), color="crimson", linestyle="--")
    ax[1].set_title(f"log(1 + vlera): skewness = {lx.skew():.2f}\nvijat: mesatarja ± 3σ")
    ax[1].set_xlabel("log(1 + €)")
    fig.suptitle(f"Pse z-score mbi të dhënat origjinale nuk funksionon: pragu 3σ = {pragu:,.0f} €", y=1.02)
    fig.tight_layout()
    ruaj_figuren(fig, "01_skewness_dhe_zscore.png")
    plt.close(fig)


def main():
    df = lexo("importet_final.csv")
    df.insert(0, "id", np.arange(len(df)))

    verifiko_grubbs()
    tabela, flamujt = krahaso_metodat(df)
    ruaj(tabela, "f2_univariat_krahasimi.csv", FAZA2)
    grubbs_te_dhenat(df)
    kontekstual(df, flamujt)
    figura_skewness(df)

    flamujt.insert(0, "id", df["id"])
    ruaj(flamujt, "f2_flamujt_univariat.csv", FAZA2)


if __name__ == "__main__":
    main()
