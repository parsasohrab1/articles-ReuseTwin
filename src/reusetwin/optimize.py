"""Multi-objective setpoint search: minimise predicted fouling, maximise flux proxy."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from reusetwin.model import TwinModel, predict_fouling


def pareto_setpoint_search(
    model: TwinModel,
    history: pd.DataFrame,
    n_candidates: int = 200,
) -> list[dict[str, Any]]:
    rng = np.random.default_rng(42)
    cols = model.feature_cols
    med = history[cols].median()
    std = history[cols].std()
    std = std.where(std > 0, med.abs() * 0.05 + 1e-6)
    candidates = []
    lo = history[cols].quantile(0.05)
    hi = history[cols].quantile(0.95)
    for _ in range(n_candidates):
        row = med + rng.normal(0, 1, size=len(cols)) * std
        row = np.clip(row, lo, hi)
        frame = pd.DataFrame([row], columns=cols)
        pred_dr = float(predict_fouling(model, frame)[0])
        flux_proxy = float(frame["J_LMH"].iloc[0]) if "J_LMH" in frame else float(history["J_LMH"].median())
        energy_proxy = float(frame["TMP0_kPa"].iloc[0]) if "TMP0_kPa" in frame else float(history["TMP0_kPa"].median())
        candidates.append(
            {
                "pred_rel_rise": pred_dr,
                "J_LMH_setpoint": flux_proxy,
                "TMP0_kPa_setpoint": energy_proxy,
                **{c: float(frame[c].iloc[0]) for c in cols},
            }
        )
    # Non-dominated: low rel_rise, high J, low TMP
    def dominated(a: dict, b: dict) -> bool:
        return (
            b["pred_rel_rise"] <= a["pred_rel_rise"]
            and b["J_LMH_setpoint"] >= a["J_LMH_setpoint"]
            and b["TMP0_kPa_setpoint"] <= a["TMP0_kPa_setpoint"]
            and (
                b["pred_rel_rise"] < a["pred_rel_rise"]
                or b["J_LMH_setpoint"] > a["J_LMH_setpoint"]
                or b["TMP0_kPa_setpoint"] < a["TMP0_kPa_setpoint"]
            )
        )

    nd = []
    for c in candidates:
        if not any(dominated(c, o) for o in candidates if o is not c):
            nd.append(c)
    nd = sorted(nd, key=lambda x: (x["pred_rel_rise"], -x["J_LMH_setpoint"]))[:15]
    return nd