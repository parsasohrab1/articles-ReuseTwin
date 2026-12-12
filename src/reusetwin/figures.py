from pathlib import Path

import matplotlib.pyplot as plt

from reusetwin.config import FIGURES, TARGET_COL


def plot_fouling_series(cycles, out_dir: Path | None = None):
    out_dir = out_dir or FIGURES
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 3))
    ax.plot(cycles["ts"], cycles[TARGET_COL], lw=0.5, alpha=0.8)
    ax.set_title("UF field cycles — relative resistance rise (rel_rise)")
    ax.set_xlabel("time")
    ax.set_ylabel("rel_rise")
    fig.autofmt_xdate()
    p = out_dir / "cycle_dR_T_timeseries.png"
    fig.savefig(p, dpi=120, bbox_inches="tight")
    plt.close(fig)
    return p