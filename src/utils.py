"""Funksione të përbashkëta për të gjitha skriptet e projektit."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "Open_DATA_Import_Janar-Dhjetor_2025.xlsx"
EXTERNAL = ROOT / "data" / "external"
PROCESSED = ROOT / "data" / "processed"
FAZA2 = PROCESSED / "faza2"               # daljet CSV të fazës 2 (nuk ruhen në Git)
FIGURAT_F2 = ROOT / "reports" / "faza2"   # figurat e fazës 2 (ruhen në Git për prezantim)
FIGURAT_F3 = ROOT / "reports" / "faza3"   # figurat statike (PNG) dhe interaktive (HTML) të fazës 3
TABLEAU = ROOT / "data" / "tableau"       # skedarët CSV që ngarkohen në Tableau Public

KOLONAT_NUMERIKE = [
    "sasia", "vlera", "netweight",
    "taksa_doganes", "taksa_akcizes", "taksa_tvsh",
]


def lexo_raw() -> pd.DataFrame:
    """Lexon Excel-in origjinal. Kodi Tarifor lexohet si tekst që të ruhen zerot në fillim."""
    return pd.read_excel(RAW, dtype={"Kodi Tarifor": str})


def lexo(emri: str) -> pd.DataFrame:
    # keep_default_na=False: kodi "NA" (Namibia) të mos lexohet si NaN; vetëm qelizat bosh janë NaN
    return pd.read_csv(PROCESSED / emri, dtype={"kodi_hs10": str, "kodi_hs4": str, "kapitulli_hs": str},
                       keep_default_na=False, na_values=[""])

def ruaj(df: pd.DataFrame, emri: str, dosja: Path = PROCESSED) -> None:
    dosja.mkdir(parents=True, exist_ok=True)
    df.to_csv(dosja / emri, index=False)
    print(f"  -> ruajtur {emri}: {df.shape[0]:,} rreshta x {df.shape[1]} kolona")

def lexo_f2(emri: str) -> pd.DataFrame:
    """Lexon një dalje të fazës 2 nga data/processed/faza2/."""
    return pd.read_csv(FAZA2 / emri, dtype={"kodi_hs10": str, "kodi_hs4": str, "kapitulli_hs": str},
                       keep_default_na=False, na_values=[""])

def ruaj_figuren(fig, emri: str, dosja: Path = FIGURAT_F2) -> None:
    dosja.mkdir(parents=True, exist_ok=True)
    fig.savefig(dosja / emri, dpi=130, bbox_inches="tight")
    print(f"  -> figura {emri}")