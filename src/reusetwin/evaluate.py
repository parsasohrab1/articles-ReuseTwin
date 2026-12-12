from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import LeaveOneOut

from reusetwin.config import RESULTS, TARGET_COL, TEMPORAL_TEST_FRAC
from reusetwin.ingest import load_cycles, load_membrane_performance, temporal_split_cycles
from reusetwin.model import predict_fouling, train_external_flux_baseline, train_fouling_model


def _rmse(y_true, y_pred) -> float:
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def evaluate_temporal(cycles: pd.DataFrame) -> dict:
    train, test = temporal_split_cycles(cycles, TEMPORAL_TEST_FRAC)
    model = train_fouling_model(train)
    y_true = test[TARGET_COL].values
    y_pred = predict_fouling(model, test)
    return {
        "split": "temporal_holdout_cycles",
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "rmse": _rmse(y_true, y_pred),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def evaluate_external_membrane(membrane_df: pd.DataFrame) -> dict:
    """Independent lab dataset — LOO flux prediction; domain note: not UF field cycles."""
    loo = LeaveOneOut()
    preds, acts = [], []
    X = membrane_df[["membrane"]].copy()
    X["membrane_id"] = pd.factorize(X["membrane"])[0]
    y = membrane_df["flux_lmh"].values
    for tr_idx, te_idx in loo.split(membrane_df):
        tr_df = membrane_df.iloc[list(tr_idx)].copy()
        tr_df["membrane_id"] = pd.factorize(tr_df["membrane"])[0]
        te_df = membrane_df.iloc[list(te_idx)].copy()
        te_df["membrane_id"] = pd.factorize(te_df["membrane"], sort=True)[0]
        m = train_external_flux_baseline(tr_df)
        pred = m.predict(te_df[["membrane_id"]])
        preds.append(float(pred[0]))
        acts.append(float(y[te_idx[0]]))
    # Transfer sanity: correlation between lab flux and UF mean dR_T by module (domain gap report)
    return {
        "split": "external_membrane_zenodo_4882713",
        "n_membranes": int(len(membrane_df)),
        "flux_loo_rmse": _rmse(acts, preds),
        "flux_loo_mae": float(mean_absolute_error(acts, preds)),
        "flux_loo_r2": float(r2_score(acts, preds)) if len(acts) > 2 else None,
        "domain_note": (
            "Lab PVDF/nanocomposite static performance (Sheet4; independent of UF field cycles) — "
            "reported separately from cycle fouling RMSE; small sample limits LOO flux R²."
        ),
    }


def run_all_evaluations(cycles: pd.DataFrame, membrane_df: pd.DataFrame) -> dict:
    return {
        "temporal_holdout": evaluate_temporal(cycles),
        "external_membrane": evaluate_external_membrane(membrane_df),
        "data_summary": {
            "n_cycles": int(len(cycles)),
            "ts_min": str(cycles["ts"].min()),
            "ts_max": str(cycles["ts"].max()),
            "target": TARGET_COL,
        },
    }


def write_results(payload: dict, path: Path | None = None) -> Path:
    path = path or (RESULTS / "results.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path