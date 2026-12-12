
**TRL5:** TRL5 — Relevant environment: 422-day UF field cycle_table (Zenodo 23024722) for fouling twin training; temporal hold-out on cycle sequence; independent lab membrane flux/rejection table (Zenodo 4882713) for external LOO benchmark; rolling cycle replay emits Pareto setpoints with latency/drift flags. UCI water treatment data not used as membrane validation.

# articles-ReuseTwin

**Digital twin** for industrial UF reuse / membrane trains: predicts cycle **relative resistance rise** (`rel_rise`) from field operating variables, searches **Pareto setpoints** (fouling vs flux vs TMP), and replays decisions over the cycle timeline.

**Author:** Mohammad Parsa Sohrabi  
**Affiliation:** Petro Pala Toos, Tehran, Iran

## Quick start

```bash
python3 -m pip install -r environment.lock
pip install -e .
python3 scripts/run_all.py
python3 -m pytest -q
```

## Data (real, public)

| Dataset | Zenodo | Role |
|---------|--------|------|
| UF/SWRO 422-day field `cycle_table.csv` | [23024722](https://zenodo.org/record/23024722) | Primary twin training |
| PVDF/nanocomposite membrane performance (Sheet4) | [4882713](https://zenodo.org/record/4882713) | **External** lab benchmark (flux LOO) |
| UCI water treatment (`uci_water_treatment.data`) | UCI | Optional process context only — **not** used as membrane validation |

Download: `python3 scripts/download_data.py` (copies from `/tmp/shardB-data` when present).

## Pipeline

| Step | Module |
|------|--------|
| Download / extract | `src/reusetwin/download.py` |
| Cycle + membrane ingest | `src/reusetwin/ingest.py` |
| Fouling twin (GradientBoosting) | `src/reusetwin/model.py` |
| Multi-objective setpoints | `src/reusetwin/optimize.py` |
| Temporal + external eval | `src/reusetwin/evaluate.py` |
| Cycle-sequence replay | `src/reusetwin/operational.py` |

Outputs: `results/results.json`, `results/pareto_setpoints.json`, `results/operational_replay.json`, `figures/`.

## TRL 5 scope (honest)

**Claim:** TRL **5** — twin + optimiser validated on **full Zenodo UF field cycles** (~18k segments, 2012–2015) with temporal hold-out, independent **lab membrane** dataset for domain-separated external metrics, and operational replay with latency / drift flags.

**Not claimed:** Live plant closed-loop control, RO stage dynamics, or transfer of UF fouling model to lab flux without domain gap (external R² may be negative on n=11 membranes).

| Evidence block | Status |
|----------------|--------|
| Primary full field dataset | ✅ Zenodo `cycle_table.csv` |
| External second real membrane dataset | ✅ Zenodo 4882713 Sheet4 (11 membranes) |
| Temporal split on cycles | ✅ |
| MOO / decision output | ✅ `pareto_setpoints.json` |
| Operational replay | ✅ |
| Unit tests + one-command run | ✅ |
| UCI as membrane evidence | ❌ (not used for validation) |

See `results/results.json` for RMSE/MAE/R² and operational stats.