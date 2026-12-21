#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reusetwin.config import RESULTS, TEMPORAL_TEST_FRAC  # noqa: E402
from reusetwin.download import download_all  # noqa: E402
from reusetwin.evaluate import run_all_evaluations, write_results  # noqa: E402
from reusetwin.figures import plot_fouling_series  # noqa: E402
from reusetwin.ingest import load_cycles, load_membrane_performance, save_processed, temporal_split_cycles  # noqa: E402
from reusetwin.model import train_fouling_model  # noqa: E402
from reusetwin.operational import run_operational  # noqa: E402
from reusetwin.optimize import pareto_setpoint_search  # noqa: E402


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    download_all()
    cycles = load_cycles()
    save_processed(cycles)
    membrane = load_membrane_performance()
    metrics = run_all_evaluations(cycles, membrane)
    operational = run_operational(cycles)
    train, _ = temporal_split_cycles(cycles, TEMPORAL_TEST_FRAC)
    model = train_fouling_model(train)
    pareto = pareto_setpoint_search(model, train)
    (RESULTS / "pareto_setpoints.json").write_text(json.dumps(pareto, indent=2), encoding="utf-8")
    plot_fouling_series(cycles)
    metrics["operational_replay"] = operational
    metrics["pareto_n"] = len(pareto)
    metrics["maturity"] = {
        "level": 5,
        "statement": (
            "Relevant environment: 422-day UF field cycle_table (Zenodo 23024722) for fouling twin training; "
            "temporal hold-out on cycle sequence; independent lab membrane flux/rejection table (Zenodo 4882713) "
            "for external LOO benchmark; rolling cycle replay emits Pareto setpoints with latency/drift flags. "
            "UCI water treatment data not used as membrane validation."
        ),
    }
    write_results(metrics)
    print(json.dumps({"status": "ok", "results": str(RESULTS / "results.json")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())