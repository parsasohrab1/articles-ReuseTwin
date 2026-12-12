#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reusetwin.download import download_all  # noqa: E402

if __name__ == "__main__":
    paths = download_all()
    for k, v in paths.items():
        print(k, v)