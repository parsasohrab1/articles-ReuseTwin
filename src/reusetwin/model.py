from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from reusetwin.config import FEATURE_COLS, TARGET_COL
from reusetwin.ingest import build_feature_frame


@dataclass
class TwinModel:
    fouling_pipeline: Pipeline
    feature_cols: list[str]


def train_fouling_model(train: pd.DataFrame) -> TwinModel:
    cols = [c for c in FEATURE_COLS if c in train.columns]
    X = train[cols]
    y = train[TARGET_COL]
    pipe = Pipeline(
        steps=[
            ("imp", SimpleImputer(strategy="median")),
            ("sc", StandardScaler()),
            ("gb", GradientBoostingRegressor(random_state=42, n_estimators=120, max_depth=4)),
        ]
    )
    pipe.fit(X, y)
    return TwinModel(fouling_pipeline=pipe, feature_cols=cols)


def predict_fouling(model: TwinModel, df: pd.DataFrame) -> np.ndarray:
    return model.fouling_pipeline.predict(df[model.feature_cols])


def train_external_flux_baseline(membrane_df: pd.DataFrame) -> Pipeline:
    """Small LOO model on independent lab membrane performance (Zenodo 4882713 Sheet4)."""
    df = membrane_df.copy()
    df["membrane_id"] = pd.factorize(df["membrane"])[0]
    X = df[["membrane_id"]]
    y = df["flux_lmh"]
    pipe = Pipeline(
        steps=[
            ("gb", GradientBoostingRegressor(random_state=0, n_estimators=50, max_depth=2)),
        ]
    )
    pipe.fit(X, y)
    return pipe