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