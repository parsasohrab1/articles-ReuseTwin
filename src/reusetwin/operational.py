from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from reusetwin.config import RESULTS, TARGET_COL, TEMPORAL_TEST_FRAC
from reusetwin.ingest import temporal_split_cycles
from reusetwin.model import predict_fouling, train_fouling_model
from reusetwin.optimize import pareto_setpoint_search


def cycle_sequence_replay(cycles: pd.DataFrame, window: int = 400) -> dict:
    train_init, _ = temporal_split_cycles(cycles, TEMPORAL_TEST_FRAC)
    latencies = []
    failures = 0
    drift_flags = 0
    decisions = []

    for i in range(window, len(cycles), 200):
        t0 = time.perf_counter()
        hist = cycles.iloc[max(0, i - window) : i]
        try:
            model = train_fouling_model(hist)
            row = cycles.iloc[i : i + 1]
            pred = float(predict_fouling(model, row)[0])
            actual = float(row[TARGET_COL].iloc[0])
            residual = actual - pred
            pareto = pareto_setpoint_search(model, hist, n_candidates=80)
            best = pareto[0] if pareto else {}
        except Exception:
            failures += 1
            continue
        latencies.append((time.perf_counter() - t0) * 1000)
        if abs(residual) > 3 * hist[TARGET_COL].std():
            drift_flags += 1
        decisions.append(
            {
                "cycle_index": i,
                "ts": str(row["ts"].iloc[0]),
                "pred_rel_rise": pred,
                "actual_rel_rise": actual,
                "residual": residual,
                "recommended_setpoint": best,
            }
        )

    lat = pd.Series(latencies)
    return {
        "replay_steps": len(latencies),
        "failures": failures,
        "drift_flags": drift_flags,
        "latency_ms": {
            "p50": float(lat.median()) if len(lat) else None,
            "p95": float(lat.quantile(0.95)) if len(lat) else None,
        },
        "sample_decisions": decisions[:20],
    }


def run_operational(cycles: pd.DataFrame, out: Path | None = None) -> dict:
    report = cycle_sequence_replay(cycles)
    out = out or (RESULTS / "operational_replay.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report