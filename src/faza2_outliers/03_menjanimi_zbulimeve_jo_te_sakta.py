"""Hapi 3 (faza 2): mënjanimi i zbulimeve jo të sakta dhe trajtimi i outlier-ave.

Jo çdo outlier është gabim, dhe jo çdo "outlier" i gjetur nga një metodë është outlier i vërtetë.
Prandaj çdo kandidat klasifikohet në njërën nga tri grupet (Java VI, "Causes of anomalies"):

  1. GABIM I TË DHËNAVE   -> korrigjohet nëse mundet, përndryshe hiqet
     G1 Vlerë simbolike: vlera ≤ 1 € dhe çmimi/kg shumë nën normalen e mallit (kontekstual Mz < −3.5)
     G2 Origjinë e pamundshme: kodi AQ (Antarktika) -> korrigjohet në "E panjohur", rreshti mbetet

  2. ZBULIM JO I SAKTË (false positive) -> rreshti mbetet si normal, flamuri hiqet
     F1 Njësia matëse: energjia elektrike (HS 2716) deklarohet në MWh, jo në kg, prandaj çmimi/kg s'ka kuptim
     F2 Akciza specifike: duhani, pijet, karburantet, qeset plastike paguajnë akcizë për njësi,
        prandaj taksat > vlera janë ligjore
     F3 Rrumbullakimi: TVSH > 20% vetëm te vlerat nën 1 €, sepse taksa rrumbullakohet në cent
     F4 Përjashtim nga taksat: taksa totale = 0 (regjime/mallra të liruara). Grupi i pikave me
        log(taksa) = 0 shkel supozimin e normalitetit të Mahalanobis-it, pa qenë anomali
     F5 Transaksion i madh por konsistent: i shënuar vetëm nga z-score mbi vlerat origjinale,
        ndërsa çmimi dhe taksat janë normale për atë mall (p.sh. nafta, gruri)
     F6 I pakonfirmuar: e shënon vetëm një metodë / pa konsensus ndërmjet metodave
     F7 Pesha shumë e vogël (< 0.1 kg): çmimi/kg "i lartë" vjen nga emëruesi i vogël dhe
        rrumbullakimi i peshës (p.sh. 0.006 kg), jo nga çmimi i mallit

  3. ANOMALI REALE -> rreshti mbetet, shënohet me flamur (objekt interesi, p.sh. nënvlerësim)
     A1 Çmim kontekstual i konfirmuar nga dy metoda (Mz dhe Grubbs brenda HS4)
     A2 Konsensus multivariat: ≥ 3 nga 6 metodat

Hyrja:  importet_final.csv, faza2/f2_flamujt_univariat.csv, faza2/f2_flamujt_multivariat.csv
Daljet: faza2/importet_faza2.csv (dataseti i pastruar me flamuj, hyrja për hapin 4 dhe fazën 3),
        faza2/importet_per_vizualizim_f2.csv, f2_klasifikimi.csv, f2_gabimet_e_hequra.csv,
        f2_anomalite_reale.csv, f2_para_pas.csv; reports/faza2/03_*.png
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.utils import FAZA2, PROCESSED, lexo, lexo_f2, ruaj, ruaj_figuren  # noqa: E402

PRAGU_MZ = 3.5
PRAGU_VOTAT = 3
KATEGORITE = {
    "G1": ("gabim", "Vlerë simbolike / e pamundshme (hiqet)"),
    "G2": ("gabim", "Origjinë e pamundshme AQ (korrigjohet)"),
    "F1": ("zbulim jo i saktë", "Njësia matëse: energjia elektrike"),
    "F2": ("zbulim jo i saktë", "Akciza specifike për njësi"),
    "F3": ("zbulim jo i saktë", "Rrumbullakimi i TVSH-së në cent"),
    "F4": ("zbulim jo i saktë", "Përjashtim nga taksat (taksa = 0)"),
    "F5": ("zbulim jo i saktë", "Transaksion i madh por konsistent"),
    "F6": ("zbulim jo i saktë", "I pakonfirmuar (pa konsensus)"),
    "F7": ("zbulim jo i saktë", "Pesha < 0.1 kg (raport i paqëndrueshëm)"),
    "A1": ("anomali reale", "Çmim kontekstual i konfirmuar"),
    "A2": ("anomali reale", "Konsensus multivariat (≥ 3 metoda)"),
}


def main():
    df = lexo("importet_final.csv")
    df.insert(0, "id", np.arange(len(df)))
    uni = lexo_f2("f2_flamujt_univariat.csv")
    multi = lexo_f2("f2_flamujt_multivariat.csv")
    assert (uni["id"] == df["id"]).all() and (multi["id"] == df["id"]).all()

    # --- Sinjalet nga hapat 1 dhe 2
    z_origjinal = uni[["z_origjinal_vlera", "z_origjinal_netweight", "z_origjinal_cmimi_per_kg"]].max(axis=1) == 1
    mz_k = uni["mz_kontekstual_vlera"]
    kontekst_mz = uni["mz_kontekstual_cmimi"] == 1
    kontekst_g = uni["grubbs_kontekstual_cmimi"] == 1
    votat = multi["votat"]
    norma_tvsh = df["taksa_tvsh"] / (df["vlera"] + df["taksa_doganes"] + df["taksa_akcizes"])
    taksa_mbi_vleren = df["norma_taksave"] > 1
    tvsh_mbi_20 = norma_tvsh > 0.205
    origjina_aq = df["kodi_vendit"] == "AQ"

    kandidat = (z_origjinal | kontekst_mz | kontekst_g | (votat >= 1)
                | taksa_mbi_vleren | tvsh_mbi_20 | origjina_aq)
    print(f"Kandidatë për outlier nga të gjitha metodat dhe kontrollet: {kandidat.sum():,} "
          f"({kandidat.mean() * 100:.1f}% e rreshtave)\n")

    # --- Klasifikimi: rregulli i parë që përputhet vendos kategorinë
    rregullat = [
        ("G1", (df["vlera"] <= 1) & (mz_k < -PRAGU_MZ)),
        ("G2", origjina_aq),
        ("F1", df["kodi_hs4"] == "2716"),
        ("F2", taksa_mbi_vleren & (df["ka_akcize"] == 1)),
        ("F3", tvsh_mbi_20 & (df["vlera"] < 1)),
        ("F7", (kontekst_mz | kontekst_g) & (mz_k > 0) & (df["netweight"] < 0.1)),
        ("A1", kontekst_mz & kontekst_g),
        ("F4", (df["taksa_totale"] == 0) & (votat >= 1)),
        ("A2", votat >= PRAGU_VOTAT),
        ("F5", z_origjinal),
        ("F6", pd.Series(True, index=df.index)),
    ]
    kodi = pd.Series("", index=df.index)
    for k, kushti in rregullat:
        kodi = kodi.mask(kandidat & (kodi == "") & kushti, k)
    df["kodi_zbulimit"] = kodi
    df["grupi_zbulimit"] = kodi.map(lambda k: KATEGORITE[k][0] if k else "normal")
    df["pershkrimi_zbulimit"] = kodi.map(lambda k: KATEGORITE[k][1] if k else "")
    df["eshte_anomali"] = (df["grupi_zbulimit"] == "anomali reale").astype(int)
    df["drejtimi_cmimit"] = np.select([mz_k > PRAGU_MZ, mz_k < -PRAGU_MZ],
                                      ["shumë i lartë", "shumë i ulët"], "normal")
    df["votat_multivariat"] = votat
    df["mz_kontekstual"] = mz_k

    klasifikimi = (df[kandidat].groupby(["grupi_zbulimit", "kodi_zbulimit", "pershkrimi_zbulimit"])
                   .agg(rreshta=("id", "size"), vlera_mln_eur=("vlera", lambda s: s.sum() / 1e6))
                   .reset_index().sort_values("kodi_zbulimit"))
    klasifikimi["perqindja_e_kandidateve"] = (klasifikimi["rreshta"] / kandidat.sum() * 100).round(2)
    klasifikimi["vlera_mln_eur"] = klasifikimi["vlera_mln_eur"].round(3)
    print("Klasifikimi i kandidatëve:")
    print(klasifikimi.to_string(index=False))
    grupet = df[kandidat]["grupi_zbulimit"].value_counts()
    print("\nSipas grupit:", grupet.to_dict())
    print("  -> Shumica dërrmuese e 'outlier-ave' ishin zbulime jo të sakta; gabimet e vërteta janë pak,\n"
          "     ndërsa anomalitë reale mbahen sepse janë pikërisht objekti i interesit (p.sh. nënvlerësim).\n")

    # Shembuj për prezantim
    kol = ["id", "emri_vendit", "kodi_hs4", "pershkrimi", "vlera", "netweight", "cmimi_per_kg",
           "taksa_totale", "kodi_zbulimit"]
    for k in ["G1", "F1", "F2", "A1"]:
        print(f"Shembull {k} ({KATEGORITE[k][1]}):")
        sh = df[df["kodi_zbulimit"] == k].sort_values("vlera", ascending=False)[kol].head(3)
        print(sh.assign(pershkrimi=sh["pershkrimi"].str[:40]).to_string(index=False), "\n")

    # --- Trajtimi
    gabimet = df[df["kodi_zbulimit"] == "G1"]
    ruaj(gabimet, "f2_gabimet_e_hequra.csv", FAZA2)
    anomalite = df[df["eshte_anomali"] == 1].sort_values("mz_kontekstual", key=np.abs, ascending=False)
    ruaj(anomalite, "f2_anomalite_reale.csv", FAZA2)
    print("Anomalitë reale sipas drejtimit të çmimit:")
    print(anomalite["drejtimi_cmimit"].value_counts().to_string())
    print("Kapitujt HS me më shumë anomali reale:")
    print(anomalite["emri_seksionit"].value_counts().head(5).to_string(), "\n")

    pastruar = df[df["kodi_zbulimit"] != "G1"].copy()
    pastruar.loc[pastruar["kodi_zbulimit"] == "G2", ["emri_vendit", "kontinenti"]] = "E panjohur"
    print(f"Hiqen {len(gabimet):,} rreshta gabim (G1); korrigjohen {origjina_aq.sum()} rreshta (G2). "
          f"Mbeten {len(pastruar):,} rreshta.")

    # Ndikimi i heqjes së gabimeve: mesatarja është e ndjeshme, mediana jo (Java IX)
    rreshta = []
    for v in ["vlera", "cmimi_per_kg", "norma_taksave"]:
        for emri, d in [("para", df), ("pas", pastruar)]:
            rreshta.append({"variabla": v, "dataseti": emri, "N": len(d), "mesatarja": d[v].mean(),
                            "mediana": d[v].median(), "devijimi_std": d[v].std(), "max": d[v].max()})
    para_pas = pd.DataFrame(rreshta).round(4)
    print("\nStatistikat para dhe pas heqjes së gabimeve:")
    print(para_pas.to_string(index=False))
    ruaj(para_pas, "f2_para_pas.csv", FAZA2)
    ruaj(klasifikimi, "f2_klasifikimi.csv", FAZA2)
    ruaj(pastruar, "importet_faza2.csv", FAZA2)

    # Versioni për vizualizim (faza 3) me flamujt e fazës 2
    viz = pd.read_csv(PROCESSED / "importet_per_vizualizim.csv", keep_default_na=False, na_values=[""],
                      dtype={"kodi_hs10": str, "kodi_hs4": str, "kapitulli_hs": str})
    assert len(viz) == len(df) and np.allclose(viz["vlera"], df["vlera"])
    viz = viz.assign(eshte_anomali=df["eshte_anomali"], grupi_zbulimit=df["grupi_zbulimit"],
                     drejtimi_cmimit=df["drejtimi_cmimit"])
    viz = viz[df["kodi_zbulimit"] != "G1"]
    if "kontinenti" in viz.columns:
        viz.loc[viz["kodi_vendit"] == "AQ", "kontinenti"] = "E panjohur"
    ruaj(viz, "importet_per_vizualizim_f2.csv", FAZA2)

    # --- Figura: nga kandidatët te vendimet
    fig, ax = plt.subplots(figsize=(10, 5))
    ngjyrat = {"gabim": "#C44E52", "zbulim jo i saktë": "#8C8C8C", "anomali reale": "#DD8452"}
    k_sort = klasifikimi.sort_values("rreshta")
    ax.barh([f"{k}  {p}" for k, p in zip(k_sort["kodi_zbulimit"], k_sort["pershkrimi_zbulimit"])],
            k_sort["rreshta"], color=k_sort["grupi_zbulimit"].map(ngjyrat))
    ax.set_xscale("log")
    for i, n in enumerate(k_sort["rreshta"]):
        ax.text(n * 1.08, i, f"{n:,}", va="center", fontsize=9)
    ax.set_xlabel("numri i rreshtave (shkallë log)")
    ax.set_title(f"Klasifikimi i {kandidat.sum():,} kandidatëve: gabime, zbulime jo të sakta, anomali reale")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=g) for g, c in ngjyrat.items()], loc="lower right")
    ruaj_figuren(fig, "03_klasifikimi_kandidateve.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
