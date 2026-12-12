from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from reusetwin.config import DATA_PROC, DATA_RAW, FEATURE_COLS, TARGET_COL, UCI_WT_PATH_FALLBACK


def load_cycles(path: Path | None = None) -> pd.DataFrame:
    path = path or (DATA_RAW / "cycle_table.csv")
    df = pd.read_csv(path)
    df["ts"] = pd.to_datetime(df["ts"], errors="coerce")
    df = df.dropna(subset=[TARGET_COL, "ts"])
    df = df.sort_values("ts").reset_index(drop=True)
    return df


def load_membrane_performance(path: Path | None = None) -> pd.DataFrame:
    path = path or (DATA_RAW / "Zenodo_membrane_antifouling.xlsx")
    raw = pd.read_excel(path, sheet_name="Sheet4", header=None)
    # Rows 3+ : membrane name, flux, flux Er, rejection, rejection Er
    rows = []
    for i in range(3, len(raw)):
        name = raw.iloc[i, 1]
        flux = raw.iloc[i, 2]
        rej = raw.iloc[i, 4]
        if pd.isna(name) or pd.isna(flux):
            continue
        name_s = str(name).strip()
        if name_s.lower() in ("membranes", "nan", ""):
            continue
        try:
            flux_v = float(flux)
            rej_v = float(rej) if not pd.isna(rej) else float("nan")
        except (TypeError, ValueError):
            continue
        if flux_v <= 0 or flux_v > 500:
            continue
        rows.append({"membrane": name_s, "flux_lmh": flux_v, "rejection_pct": rej_v})
    return pd.DataFrame(rows)


def optional_uci_features() -> pd.DataFrame | None:
    p = UCI_WT_PATH_FALLBACK
    if not p.exists():
        return None
    col_names = [f"f{i}" for i in range(36)]
    try:
        uci = pd.read_csv(p, header=None, names=col_names)
        return uci.select_dtypes(include=[np.number]).mean().to_frame("uci_mean").T
    except Exception:
        return None


def build_feature_frame(cycles: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in FEATURE_COLS if c in cycles.columns]
    X = cycles[cols].copy()
    X = X.replace([np.inf, -np.inf], np.nan)
    return X


def temporal_split_cycles(cycles: pd.DataFrame, test_frac: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    n = len(cycles)
    cut = int(n * (1 - test_frac))
    cut = max(cut, 1)
    return cycles.iloc[:cut].copy(), cycles.iloc[cut:].copy()


def save_processed(cycles: pd.DataFrame) -> Path:
    DATA_PROC.mkdir(parents=True, exist_ok=True)
    out = DATA_PROC / "cycles_clean.csv"
    cycles.to_csv(out, index=False)
    return out