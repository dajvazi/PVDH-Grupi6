"""Ekzekuton hapat e fazës 2 me radhë: python src/faza2_outliers/main.py

Kërkon që të jetë ekzekutuar më parë faza 1 (data/processed/importet_final.csv).
"""
import runpy
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.utils import PROCESSED  # noqa: E402

HAPAT = [
    "01_detektimi_univariat.py",
    "02_detektimi_multivariat.py",
    "03_menjanimi_zbulimeve_jo_te_sakta.py",
    "04_eksplorimi_statistika.py",
]

if __name__ == "__main__":
    if not (PROCESSED / "importet_final.csv").exists():
        sys.exit("Mungon data/processed/importet_final.csv. Ekzekutoni fillimisht: "
                 "python src/faza1_preprocesimi/main.py")
    dosja = Path(__file__).resolve().parent
    for hapi in HAPAT:
        print(f"\n===== {hapi} =====")
        runpy.run_path(str(dosja / hapi), run_name="__main__")