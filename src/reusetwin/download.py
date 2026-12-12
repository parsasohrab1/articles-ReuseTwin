from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

import requests

from reusetwin.config import (
    DATA_RAW,
    MEMBRANE_XLSX_NAME,
    MEMBRANE_ZENODO_URL,
    UF_ZENODO_URL,
    UF_ZIP_NAME,
)


def _fetch(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    shard = Path("/tmp/shardB-data") / dest.name
    if shard.exists():
        shutil.copy2(shard, dest)
        return dest
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                if chunk:
                    f.write(chunk)
    return dest


def download_uf_archive() -> Path:
    return _fetch(UF_ZENODO_URL, DATA_RAW / UF_ZIP_NAME)


def download_membrane_xlsx() -> Path:
    return _fetch(MEMBRANE_ZENODO_URL, DATA_RAW / MEMBRANE_XLSX_NAME)


def extract_cycle_table(zip_path: Path, dest_csv: Path | None = None) -> Path:
    dest_csv = dest_csv or (DATA_RAW / "cycle_table.csv")
    if dest_csv.exists() and dest_csv.stat().st_size > 1_000_000:
        return dest_csv
    with zipfile.ZipFile(zip_path) as zf:
        member = next(n for n in zf.namelist() if n.endswith("data/cycle_table.csv"))
        dest_csv.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(member) as src, dest_csv.open("wb") as out:
            out.write(src.read())
    return dest_csv


def download_all() -> dict[str, Path]:
    uf_zip = download_uf_archive()
    membrane = download_membrane_xlsx()
    cycle_csv = extract_cycle_table(uf_zip)
    return {"uf_zip": uf_zip, "cycle_table": cycle_csv, "membrane_xlsx": membrane}