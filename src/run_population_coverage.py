#!/usr/bin/env python3
"""
Official IEDB Population Coverage Runner for v3.1 and v4 Constructs
===================================================================

Runs the official IEDB standalone Population Coverage engine
(https://downloads.iedb.org/tools/retrieve_package.php?tool=population)
against the verified strong-binder epitope-allele tables for v3.1 and v4
across World and seven geographic regions, writing
results/population_coverage_verified.json.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "population_coverage_verified.json"
DOWNLOAD_URL = "https://downloads.iedb.org/tools/retrieve_package.php?tool=population"

PANELS = {
    "v3.1": [
        ("LPFNDGVYF", "HLA-B*35:01"),
        ("RLFRKSNLK", "HLA-A*03:01"),
        ("FPNITNLCPF", "HLA-B*35:01"),
        ("VLYNSASFSTFK", "HLA-A*03:01"),
        ("QTLLALHRSYLTPGD", "HLA-DRB1*15:01"),
        ("INITRFQTLLALHRS", "HLA-DRB1*15:01"),
    ],
    "v4": [
        ("LPFNDGVYF", "HLA-B*35:01"),
        ("RLFRKSNLK", "HLA-A*03:01"),
        ("FPNITNLSPF", "HLA-B*35:01,HLA-B*07:02"),
        ("YLQPRTFLL", "HLA-A*02:01,HLA-B*08:01"),
        ("QTLLALHRSYLTPGD", "HLA-DRB1*15:01"),
        ("VNFNFNGLTGTGVLT", "HLA-DRB1*01:01"),
    ],
}

POPULATIONS = [
    "World",
    "Europe",
    "North America",
    "East Asia",
    "South Asia",
    "South America",
    "West Africa",
    "East Africa",
]


def prepare_iedb_tool(work_dir: Path) -> Path:
    tgz = work_dir / "population_coverage.tar.gz"
    urllib.request.urlretrieve(DOWNLOAD_URL, tgz)
    with tarfile.open(tgz, "r:gz") as tf:
        tf.extractall(work_dir)
    calc_py = next(work_dir.rglob("calculate_population_coverage.py"))
    # Python 3.12+ compatibility: avoid removed pkg_resources import
    init_py = calc_py.parent / "population_coverage_pickle" / "__init__.py"
    text = init_py.read_text(encoding="utf-8")
    if "pkg_resources" in text:
        init_py.write_text(
            "import os\nimport pickle\n"
            'pickle_file_path = os.path.join(os.path.dirname(__file__), "population_genotype_map.p")\n'
            'with open(pickle_file_path, "rb") as pickle_file:\n'
            "    population_coverage = pickle.load(pickle_file)\n"
            "    country_ethnicity = pickle.load(pickle_file)\n"
            "    ethnicity = pickle.load(pickle_file)\n",
            encoding="utf-8",
        )
    return calc_py


def main() -> None:
    out_data = {
        "status": "VERIFIED_OFFICIAL_IEDB_POPULATION_COVERAGE",
        "tool_source": DOWNLOAD_URL,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "populations": POPULATIONS,
        "constructs": {},
    }
    with tempfile.TemporaryDirectory(prefix="iedb_pop_") as tmp:
        work = Path(tmp)
        calc_py = prepare_iedb_tool(work)
        for cid, rows in PANELS.items():
            tsv = work / f"{cid}.txt"
            tsv.write_text("\n".join(f"{p}\t{a}" for p, a in rows) + "\n", encoding="utf-8")
            out_data["constructs"][cid] = {
                "epitope_alleles": [{"peptide": p, "alleles": a.split(",")} for p, a in rows],
                "coverage": {},
            }
            for mhc_opt in ("I", "II", "combined"):
                res = subprocess.run(
                    [sys.executable, str(calc_py), "-p", ",".join(POPULATIONS), "-c", mhc_opt, "-f", str(tsv)],
                    cwd=calc_py.parent,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                parsed = {}
                for line in res.stdout.splitlines():
                    parts = line.strip().split("\t")
                    if len(parts) >= 4 and parts[0] in POPULATIONS and parts[1].endswith("%"):
                        parsed[parts[0]] = {
                            "coverage_pct": float(parts[1].rstrip("%")),
                            "average_hit": float(parts[2]),
                            "pc90": float(parts[3]),
                        }
                out_data["constructs"][cid]["coverage"][mhc_opt] = parsed
    OUT.write_text(json.dumps(out_data, indent=2), encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
