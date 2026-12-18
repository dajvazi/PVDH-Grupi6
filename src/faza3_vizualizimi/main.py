"""Ekzekuton hapat e fazës 3 me radhë: python src/faza3_vizualizimi/main.py

Kërkon që të jetë ekzekutuar më parë faza 2 (data/processed/faza2/importet_per_vizualizim_f2.csv).
"""
import runpy
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.utils import FAZA2  # noqa: E402

HAPAT = [
    "01_vizualizimi_statik.py",
    "02_vizualizimi_interaktiv.py",
    "03_vizualizimi_shumedimensional.py",
]

if __name__ == "__main__":
    if not (FAZA2 / "importet_per_vizualizim_f2.csv").exists():
        sys.exit("Mungon data/processed/faza2/importet_per_vizualizim_f2.csv. Ekzekutoni fillimisht: "
                 "python src/faza2_outliers/main.py")
    dosja = Path(__file__).resolve().parent
    for hapi in HAPAT:
        print(f"\n===== {hapi} =====")
        runpy.run_path(str(dosja / hapi), run_name="__main__")
