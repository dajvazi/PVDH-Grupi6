"""Hapi 2 (faza 2): detektimi multivariat i përjashtuesve.

Vetitë: log(vlera), log(pesha neto), log(taksa totale), të standardizuara (z-score).
Një import mund të ketë vlerë normale dhe peshë normale, por kombinimi të jetë i pazakontë
(p.sh. 500 kg mall për 2 €). Këtë e kapin vetëm metodat multivariate.

Metodat sipas katër familjeve të ligjëratës (Java VII):
  - Statistikore:   distanca Mahalanobis, D² > χ²(df = 3, 0.999)
  - Afërsia:        distanca deri te fqinji i k-të (k = 10)
  - Densiteti:      Local Outlier Factor (LOF, k = 20)
  - Klasterimi:     K-Means, distanca deri te qendra e klasterit
  - Të tjera:       Isolation Forest, One-class SVM
Për metodat që japin vetëm një rezultat (score), pragu është 1% e rreshtave me rezultatin më të lartë.

Hyrja:  data/processed/importet_final.csv
Daljet: data/processed/faza2/f2_flamujt_multivariat.csv, f2_multivariat_permbledhje.csv,
        f2_multivariat_jaccard.csv; reports/faza2/02_*.png
"""
import sys
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import seaborn as sns  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.utils import FAZA2, lexo, ruaj, ruaj_figuren  # noqa: E402

VETITE = ["log_vlera", "log_netweight", "log_taksa_totale"]
NDOTJA = 0.01           # 1% e rreshtave për metodat me score
SEED = 42


def pragu_top(score: np.ndarray, pjesa: float = NDOTJA) -> np.ndarray:
    return score >= np.quantile(score, 1 - pjesa)


def mahalanobis(X: np.ndarray) -> np.ndarray:
    """D²(x) = (x − x̄)ᵀ S⁻¹ (x − x̄); merr parasysh korrelacionin ndërmjet vetive."""
    d = X - X.mean(axis=0)
    s_inv = np.linalg.inv(np.cov(X, rowvar=False))
    return np.einsum("ij,jk,ik->i", d, s_inv, d)


def main():
    df = lexo("importet_final.csv")
    ids = np.arange(len(df))
    X = StandardScaler().fit_transform(df[VETITE])
    print("Korrelacioni ndërmjet vetive (log):")
    print(df[VETITE].corr().round(3).to_string(), "\n")

    flamujt = pd.DataFrame({"id": ids})
    rezultatet = {}
    kohet = {}

    # 1) Statistikore: Mahalanobis me pragun teorik χ²
    t = time.perf_counter()
    d2 = mahalanobis(X)
    pragu_chi2 = chi2.ppf(0.999, df=len(VETITE))
    rezultatet["mahalanobis"] = d2
    flamujt["mahalanobis"] = (d2 > pragu_chi2).astype(int)
    kohet["mahalanobis"] = time.perf_counter() - t
    # Krahasim me Euklidianen: e njëjta sasi pikash, por cilat?
    euk = np.sqrt((X ** 2).sum(axis=1))
    n_m = int(flamujt["mahalanobis"].sum())
    top_euk = euk >= np.sort(euk)[-n_m]
    vetem_m = int(((flamujt["mahalanobis"] == 1) & ~top_euk).sum())
    print(f"Mahalanobis: pragu χ²(3, 0.999) = {pragu_chi2:.2f} -> {n_m:,} outlier-a")
    print(f"  Nga këto, {vetem_m:,} NUK janë ndër {n_m:,} pikat më të largëta në distancën Euklidiane:\n"
          "  ato nuk janë ekstreme në asnjë veti, por shkojnë kundër korrelacionit (si pika A në slajdin 5).\n")

    # 2) Afërsia: distanca deri te fqinji i k-të
    t = time.perf_counter()
    nn = NearestNeighbors(n_neighbors=11).fit(X)          # 11 = vetë pika + 10 fqinj
    dist_k = nn.kneighbors(X)[0][:, -1]
    rezultatet["knn"] = dist_k
    flamujt["knn"] = pragu_top(dist_k).astype(int)
    kohet["knn"] = time.perf_counter() - t

    # 3) Densiteti: LOF (raporti i densitetit të fqinjëve me densitetin e pikës)
    t = time.perf_counter()
    lof = LocalOutlierFactor(n_neighbors=20, contamination=NDOTJA)
    flamujt["lof"] = (lof.fit_predict(X) == -1).astype(int)
    rezultatet["lof"] = -lof.negative_outlier_factor_
    kohet["lof"] = time.perf_counter() - t

    # 4) Klasterimi: K-Means, distanca deri te qendra më e afërt
    t = time.perf_counter()
    km = KMeans(n_clusters=6, n_init=10, random_state=SEED).fit(X)
    dist_q = np.linalg.norm(X - km.cluster_centers_[km.labels_], axis=1)
    rezultatet["kmeans"] = dist_q
    flamujt["kmeans"] = pragu_top(dist_q).astype(int)
    kohet["kmeans"] = time.perf_counter() - t
    print("Madhësitë e klasterave K-Means:", np.bincount(km.labels_).tolist())

    # 5) Isolation Forest
    t = time.perf_counter()
    iso = IsolationForest(contamination=NDOTJA, random_state=SEED, n_jobs=-1).fit(X)
    flamujt["isolation_forest"] = (iso.predict(X) == -1).astype(int)
    rezultatet["isolation_forest"] = -iso.score_samples(X)
    kohet["isolation_forest"] = time.perf_counter() - t

    # 6) One-class SVM (trajnohet mbi një mostër 20,000 për shkak të kompleksitetit O(n²))
    t = time.perf_counter()
    rng = np.random.default_rng(SEED)
    mostra = rng.choice(len(X), size=20_000, replace=False)
    oc = OneClassSVM(nu=NDOTJA, gamma="scale").fit(X[mostra])
    sc = -oc.decision_function(X)
    rezultatet["one_class_svm"] = sc
    flamujt["one_class_svm"] = (sc > 0).astype(int)
    kohet["one_class_svm"] = time.perf_counter() - t

    metodat = ["mahalanobis", "knn", "lof", "kmeans", "isolation_forest", "one_class_svm"]
    flamujt["votat"] = flamujt[metodat].sum(axis=1)
    for m in metodat:
        flamujt[f"score_{m}"] = np.round(rezultatet[m], 4)

    permbledhje = pd.DataFrame({
        "metoda": metodat,
        "familja": ["statistikore", "afërsia", "densiteti", "klasterimi", "ansambël pemësh", "kufiri"],
        "outlier": [int(flamujt[m].sum()) for m in metodat],
        "koha_s": [round(kohet[m], 2) for m in metodat],
    })
    permbledhje["perqindja"] = (permbledhje["outlier"] / len(df) * 100).round(2)
    print("\nPërmbledhja e metodave multivariate:")
    print(permbledhje.to_string(index=False))

    # Përputhja ndërmjet metodave: ngjashmëria Jaccard e bashkësive të outlier-ave (Java VIII)
    jac = pd.DataFrame(index=metodat, columns=metodat, dtype=float)
    for a in metodat:
        for b in metodat:
            A, B = flamujt[a] == 1, flamujt[b] == 1
            jac.loc[a, b] = (A & B).sum() / (A | B).sum()
    print("\nNgjashmëria Jaccard ndërmjet bashkësive të outlier-ave:")
    print(jac.round(2).to_string())
    print("\nNumri i metodave që e shënojnë një rresht si outlier (votat):")
    print(flamujt["votat"].value_counts().sort_index().to_string())

    ruaj(flamujt, "f2_flamujt_multivariat.csv", FAZA2)
    ruaj(permbledhje, "f2_multivariat_permbledhje.csv", FAZA2)
    ruaj(jac.round(3).reset_index(names="metoda"), "f2_multivariat_jaccard.csv", FAZA2)

    # --- Figurat
    fig, ax = plt.subplots(figsize=(6.5, 5))
    sns.heatmap(jac.astype(float), annot=True, fmt=".2f", cmap="Blues", vmin=0, vmax=1, ax=ax)
    ax.set_title("Përputhja e metodave (Jaccard i bashkësive të outlier-ave)")
    ruaj_figuren(fig, "02_jaccard_metodat.png")
    plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    rend = np.argsort(flamujt["votat"].values)         # outlier-at vizatohen të fundit (sipër)
    sc = ax[0].scatter(df["log_netweight"].values[rend], df["log_vlera"].values[rend],
                       c=flamujt["votat"].values[rend], cmap="YlOrRd", s=3, alpha=0.6)
    fig.colorbar(sc, ax=ax[0], label="numri i metodave (votat)")
    ax[0].set_xlabel("log(1 + pesha neto kg)")
    ax[0].set_ylabel("log(1 + vlera €)")
    ax[0].set_title("Outlier-at multivariatë: larg diagonales vlerë–peshë")
    m2 = flamujt["mahalanobis"].values == 1
    ax[1].scatter(df["log_netweight"][~m2], df["log_taksa_totale"][~m2], s=2, alpha=0.2, color="grey",
                  label="normale")
    ax[1].scatter(df["log_netweight"][m2], df["log_taksa_totale"][m2], s=4, color="crimson",
                  label=f"Mahalanobis D² > {pragu_chi2:.1f}")
    ax[1].set_xlabel("log(1 + pesha neto kg)")
    ax[1].set_ylabel("log(1 + taksa totale €)")
    ax[1].legend(markerscale=4)
    ax[1].set_title("Mahalanobis: pikat kundër korrelacionit")
    fig.tight_layout()
    ruaj_figuren(fig, "02_multivariat_scatter.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
