from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import LeaveOneOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from reusetwin.config import RESULTS, TARGET_COL, TEMPORAL_TEST_FRAC
from reusetwin.ingest import load_cycles, load_membrane_performance, temporal_split_cycles
from reusetwin.model import predict_fouling, train_external_flux_baseline, train_fouling_model


def _rmse(y_true, y_pred) -> float:
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def _metrics_block(y_true, y_pred) -> dict:
    return {
        "rmse": _rmse(y_true, y_pred),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def evaluate_temporal(cycles: pd.DataFrame) -> dict:
    train, test = temporal_split_cycles(cycles, TEMPORAL_TEST_FRAC)
    model = train_fouling_model(train)
    y_true = test[TARGET_COL].values
    y_pred = predict_fouling(model, test)

    cols = [c for c in model.feature_cols if c in train.columns]
    mean_const = float(train[TARGET_COL].mean())
    y_mean = np.full_like(y_true, mean_const, dtype=float)

    # Persistence: previous cycle rel_rise on the sorted timeline (test rows are a tail slice).
    prev = cycles[TARGET_COL].shift(1)
    y_persist = prev.iloc[test.index].fillna(mean_const).values

    ridge = Pipeline(
        [
            ("imp", SimpleImputer(strategy="median")),
            ("sc", StandardScaler()),
            ("rg", Ridge(alpha=1.0, random_state=42)),
        ]
    )
    ridge.fit(train[cols], train[TARGET_COL])
    y_ridge = ridge.predict(test[cols])

    return {
        "split": "temporal_holdout_cycles",
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        **_metrics_block(y_true, y_pred),
        "production_model": "gradient_boosting",
        "baselines": {
            "global_mean": {**_metrics_block(y_true, y_mean), "description": "constant training-set mean rel_rise"},
            "persistence_prev_cycle": {
                **_metrics_block(y_true, y_persist),
                "description": "previous cycle rel_rise on the temporal sequence",
            },
            "ridge_regression": {
                **_metrics_block(y_true, y_ridge),
                "description": "ridge on the same operating features as the twin",
            },
        },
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