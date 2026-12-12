import pandas as pd

from reusetwin.ingest import temporal_split_cycles
from reusetwin.optimize import pareto_setpoint_search
from reusetwin.model import train_fouling_model


def test_temporal_split():
    df = pd.DataFrame({"ts": pd.date_range("2020-01-01", periods=100), "rel_rise": [x * 0.01 for x in range(100)], "VFD": 1.0, "Qfeed": 2.0, "TMP0_kPa": 3.0, "bw_s": 5.0, "Qbw_GPM": 6.0, "J_LMH": 7.0, "R_ini": 8.0})
    tr, te = temporal_split_cycles(df, 0.2)
    assert len(tr) == 80
    assert len(te) == 20


def test_pareto_nonempty():
    df = pd.DataFrame(
        {
            "rel_rise": [0.1, 0.2, 0.15] * 30,
            "VFD": 10,
            "Qfeed": 20,
            "TMP0_kPa": 100,
            "bw_s": 30,
            "Qbw_GPM": 2,
            "J_LMH": 50,
            "R_ini": 1e11,
        }
    )
    m = train_fouling_model(df)
    p = pareto_setpoint_search(m, df, n_candidates=50)
    assert len(p) >= 1