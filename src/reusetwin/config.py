from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROC = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

UF_ZENODO_URL = "https://zenodo.org/api/records/23024722/files/Zenodo_uf_swro_422d.zip/content"
MEMBRANE_ZENODO_URL = "https://zenodo.org/api/records/4882713/files/Zenodo_data.xlsx/content"

UF_ZIP_NAME = "Zenodo_uf_swro_422d.zip"
MEMBRANE_XLSX_NAME = "Zenodo_membrane_antifouling.xlsx"
UCI_WT_PATH_FALLBACK = Path("/tmp/shardB-data/uci_water_treatment.data")

TARGET_COL = "rel_rise"
FEATURE_COLS = ["VFD", "Qfeed", "TMP0_kPa", "bw_s", "Qbw_GPM", "J_LMH", "R_ini"]
TEMPORAL_TEST_FRAC = 0.2