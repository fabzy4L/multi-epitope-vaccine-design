#!/usr/bin/env python3
"""
Real IEDB Decoy Benchmark, v4 Epitope Verification, and Proteasomal Processing Check
=====================================================================================

Replaces the withdrawn synthetic decoy benchmark (results/RETRACTED_decoy_benchmark.md)
by submitting all 1,000 composition-matched decoys in results/decoy_candidates.fasta
to the live IEDB REST API (netmhcpan_ba for MHC-I, netmhciipan_ba for MHC-II) across
the same 19-allele panel used in the SARS-CoV-2 S1 screen.

Also scores the proposed v4 epitope panel (including Cys8->Ser FPNITNLSPF) across all
19 alleles and runs IEDB proteasomal processing (netmhcpan + immunoproteasome + TAP)
across v3, v3.1, and v4 constructs.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

MHCI_URL = "https://tools-cluster-interface.iedb.org/tools_api/mhci/"
MHCII_URL = "https://tools-cluster-interface.iedb.org/tools_api/mhcii/"
PROC_URL = "https://tools-cluster-interface.iedb.org/tools_api/processing/"

MHCI_ALLELES = [
    "HLA-A*01:01", "HLA-A*02:01", "HLA-A*03:01", "HLA-A*24:02",
    "HLA-B*07:02", "HLA-B*08:01", "HLA-B*35:01", "HLA-B*40:01",
    "HLA-C*06:02", "HLA-C*07:01", "HLA-C*07:02",
]
MHCII_ALLELES = [
    "HLA-DRB1*01:01", "HLA-DRB1*03:01", "HLA-DRB1*04:01", "HLA-DRB1*07:01",
    "HLA-DRB1*09:01", "HLA-DRB1*11:01", "HLA-DRB1*13:01", "HLA-DRB1*15:01",
]

# Parent epitopes and their matched primary allele from verified_strong_binders.csv
PARENT_ALLELES = {
    "RLFRKSNLK": ("I", "HLA-A*03:01"),
    "LPFNDGVYF": ("I", "HLA-B*35:01"),
    "FPNITNLCPF": ("I", "HLA-B*35:01"),
    "YLQPRTFLL": ("I", "HLA-A*02:01"),
    "VASQSIIAY": ("I", "HLA-B*35:01"),
    "LYNSASFSTF": ("I", "HLA-A*24:02"),
    "VLSFELLHAPATVCG": ("II", "HLA-DRB1*01:01"),
    "QTLLALHRSYLTPGD": ("II", "HLA-DRB1*15:01"),
    "INITRFQTLLALHRS": ("II", "HLA-DRB1*15:01"),
    "QTLLALHRSYLT": ("II", "HLA-DRB1*15:01"),
}

CONSTRUCTS = {
    "v3": (
        "MKKLLFAIPLVVPFYSHSGGGSAPPHALSGPGPGQTLLALHRSYLTPGDGPGPGINITRFQTLLALHRS"
        "KKGPGPGKKLPFNDGVYFAAYRLFRKSNLKAAYFPNITNLCPFAAYVLYNSASFSTFKGGGSPAPAPGSHHHHHH"
    ),
    "v3.1": (
        "MKKLLFAIPLVVPFYSHSGGGSAPPHALSGPGPGQTLLALHRSYLTPGDGPGPGINITRFQTLLALHRS"
        "KKGPGPGLPFNDGVYFAAYRLFRKSNLKAAYFPNITNLCPFAAYVLYNSASFSTFKGGGSPAPAPGSHHHHHH"
    ),
    "v4": (
        "MKKLLFAIPLVVPFYSHSGGGSAPPHALSGPGPGQTLLALHRSYLTPGDGPGPGVNFNFNGLTGTGVLT"
        "KKGPGPGLPFNDGVYFAAYRLFRKSNLKAAYFPNITNLSPFAAYYLQPRTFLLGGGSPAPAPGSHHHHHH"
    ),
}


def post_iedb(url: str, payload: dict[str, str], retries: int = 3) -> list[dict[str, str]]:
    encoded = urllib.parse.urlencode(payload).encode("utf-8")
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, data=encoded)
            with urllib.request.urlopen(req, timeout=120) as resp:
                text = resp.read().decode("utf-8", errors="replace").strip()
            lines = [ln for ln in text.splitlines() if ln.strip()]
            if not lines or "\t" not in lines[0]:
                raise RuntimeError(f"Unexpected IEDB response: {text[:240]}")
            reader = csv.DictReader(lines, delimiter="\t")
            return list(reader)
        except Exception as exc:
            if attempt == retries:
                raise
            print(f"  retry {attempt}/{retries} after {exc}")
            time.sleep(2 * attempt)
    return []


def parse_decoy_fasta(path: Path) -> list[tuple[str, str, str]]:
    entries = []
    lines = [l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    for i in range(0, len(lines), 2):
        hdr = lines[i].lstrip(">")
        seq = lines[i + 1]
        parent = hdr.split("parent=")[-1] if "parent=" in hdr else ""
        entries.append((hdr, parent, seq))
    return entries


def ks_two_sample(x: list[float], y: list[float]) -> tuple[float, float]:
    """Exact two-sample KS statistic D and asymptotic Kolmogorov p-value."""
    xs = sorted(x)
    ys = sorted(y)
    n1, n2 = len(xs), len(ys)
    i = j = 0
    d_max = 0.0
    while i < n1 and j < n2:
        v = min(xs[i], ys[j])
        while i < n1 and xs[i] <= v:
            i += 1
        while j < n2 and ys[j] <= v:
            j += 1
        d = abs(i / n1 - j / n2)
        if d > d_max:
            d_max = d
    en = math.sqrt(n1 * n2 / (n1 + n2))
    lam = (en + 0.12 + 0.11 / en) * d_max
    if lam <= 0:
        return d_max, 1.0
    p = 2.0 * sum(((-1) ** (k - 1)) * math.exp(-2.0 * (k * lam) ** 2) for k in range(1, 101))
    return d_max, max(0.0, min(1.0, p))


def mann_whitney_u(x: list[float], y: list[float]) -> tuple[float, float, float]:
    """Two-sided Mann-Whitney U with tie correction (normal approximation)."""
    n1, n2 = len(x), len(y)
    combined = [(v, 0) for v in x] + [(v, 1) for v in y]
    combined.sort(key=lambda t: t[0])
    ranks = [0.0] * (n1 + n2)
    tie_term = 0.0
    i = 0
    while i < len(combined):
        j = i + 1
        while j < len(combined) and combined[j][0] == combined[i][0]:
            j += 1
        avg_rank = 0.5 * (i + 1 + j)
        for k in range(i, j):
            ranks[k] = avg_rank
        t = j - i
        if t > 1:
            tie_term += t * (t * t - 1)
        i = j
    r1 = sum(ranks[k] for k in range(len(combined)) if combined[k][1] == 0)
    u1 = r1 - n1 * (n1 + 1) / 2.0
    mu = n1 * n2 / 2.0
    n = n1 + n2
    sigma = math.sqrt((n1 * n2 / 12.0) * ((n + 1) - tie_term / (n * (n - 1))))
    if sigma == 0:
        return u1, 0.0, 1.0
    z = (u1 - mu) / sigma
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return u1, z, p


def run_decoy_benchmark() -> dict:
    entries = parse_decoy_fasta(RESULTS / "decoy_candidates.fasta")
    print(f"Loaded {len(entries)} decoys from decoy_candidates.fasta")

    # Group by (class, length) for clean IEDB batch calls
    groups: dict[tuple[str, int], list[tuple[str, str, str]]] = defaultdict(list)
    for hdr, parent, seq in entries:
        cls, _ = PARENT_ALLELES[parent]
        groups[(cls, len(seq))].append((hdr, parent, seq))

    all_rows: list[dict] = []

    # Score parents + decoys on exact parent-matched allele AND full allele panel
    for (cls, length), items in sorted(groups.items()):
        alleles = MHCI_ALLELES if cls == "I" else MHCII_ALLELES
        url = MHCI_URL if cls == "I" else MHCII_URL
        method = "netmhcpan_ba" if cls == "I" else "netmhciipan_ba"

        # Process in chunks of 100 sequences
        chunk_size = 100
        for ci in range(0, len(items), chunk_size):
            chunk = items[ci:ci + chunk_size]
            fasta = "".join(f">{h}\n{s}\n" for h, _, s in chunk)
            print(f"  Submitting MHC-{cls} len={length} chunk {ci//chunk_size+1}/{(len(items)+chunk_size-1)//chunk_size} ({len(chunk)} seqs × {len(alleles)} alleles)...")
            payload = {
                "method": method,
                "sequence_text": fasta,
                "allele": ",".join(alleles),
                "length": ",".join([str(length)] * len(alleles)) if cls == "I" else str(length),
            }
            resp = post_iedb(url, payload)
            # Map seq_num (1-indexed) back to (hdr, parent)
            for r in resp:
                idx = int(r["seq_num"]) - 1
                hdr, parent, _ = chunk[idx]
                ic50 = float(r["ic50"])
                rank = float(r.get("percentile_rank", r.get("rank", "nan")))
                all_rows.append({
                    "decoy_id": hdr.split("|")[0],
                    "parent_peptide": parent,
                    "parent_allele": PARENT_ALLELES[parent][1],
                    "mhc_class": cls,
                    "allele": r["allele"],
                    "peptide": r["peptide"],
                    "length": int(r["length"]),
                    "ic50": ic50,
                    "rank": rank,
                    "is_parent_allele": r["allele"] == PARENT_ALLELES[parent][1],
                    "is_strong_binder": (ic50 < 50.0) and (rank < (0.5 if cls == "I" else 1.0)),
                })

    # Write full raw decoy CSV
    out_csv = RESULTS / "decoy_iedb_predictions.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print(f"Wrote {out_csv} ({len(all_rows)} rows)")

    # Load verified real S1 strong binders
    vsb_path = RESULTS / "sars_cov2/iedb_predictions/processed_results/verified_strong_binders.csv"
    vsb = list(csv.DictReader(vsb_path.open(encoding="utf-8")))
    real_ic50_all = [float(r["ic50"]) for r in vsb]
    real_rank_all = [float(r["rank"]) for r in vsb]

    # Matched-allele parent rows vs matched-allele decoy rows
    parent_rows = [
        r for r in vsb
        if r["peptide"] in PARENT_ALLELES and r["allele"] == PARENT_ALLELES[r["peptide"]][1]
    ]
    parent_ic50 = [float(r["ic50"]) for r in parent_rows]
    parent_rank = [float(r["rank"]) for r in parent_rows]

    decoy_matched = [r for r in all_rows if r["is_parent_allele"]]
    decoy_matched_ic50 = [r["ic50"] for r in decoy_matched]
    decoy_matched_rank = [r["rank"] for r in decoy_matched]

    decoy_all_ic50 = [r["ic50"] for r in all_rows]
    decoy_all_rank = [r["rank"] for r in all_rows]
    decoy_sb_all = [r for r in all_rows if r["is_strong_binder"]]
    decoy_sb_matched = [r for r in decoy_matched if r["is_strong_binder"]]

    ks_ic50_matched, p_ks_ic50_matched = ks_two_sample(parent_ic50, decoy_matched_ic50)
    u_ic50_m, z_ic50_m, p_mwu_ic50_m = mann_whitney_u(parent_ic50, decoy_matched_ic50)

    ks_ic50_vs74, p_ks_ic50_vs74 = ks_two_sample(real_ic50_all, decoy_all_ic50)
    u_ic50_74, z_ic50_74, p_mwu_ic50_74 = mann_whitney_u(real_ic50_all, decoy_all_ic50)

    ks_rank_vs74, p_ks_rank_vs74 = ks_two_sample(real_rank_all, decoy_all_rank)

    # Per-parent breakdown
    per_parent = {}
    for parent, (cls, al) in PARENT_ALLELES.items():
        p_match = [float(r["ic50"]) for r in parent_rows if r["peptide"] == parent]
        d_match = [r for r in decoy_matched if r["parent_peptide"] == parent]
        d_ic50s = [r["ic50"] for r in d_match]
        d_sbs = sum(1 for r in d_match if r["is_strong_binder"])
        per_parent[parent] = {
            "mhc_class": cls,
            "allele": al,
            "parent_ic50_nm": p_match[0] if p_match else None,
            "n_decoys": len(d_match),
            "decoy_median_ic50_nm": round(statistics.median(d_ic50s), 2),
            "decoy_min_ic50_nm": round(min(d_ic50s), 2),
            "decoy_strong_binders": d_sbs,
            "decoy_sb_rate_pct": round(100.0 * d_sbs / len(d_match), 2),
        }

    summary = {
        "status": "VERIFIED_REAL_IEDB",
        "replaces": "results/RETRACTED_decoy_benchmark.md",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "methods": {"mhc_i": "IEDB netmhcpan_ba (NetMHCpan-4.1)", "mhc_ii": "IEDB netmhciipan_ba (NetMHCIIpan-4.0)"},
        "counts": {
            "n_decoys": len(entries),
            "total_decoy_predictions": len(all_rows),
            "decoy_predictions_mhc_i": sum(1 for r in all_rows if r["mhc_class"] == "I"),
            "decoy_predictions_mhc_ii": sum(1 for r in all_rows if r["mhc_class"] == "II"),
            "decoy_strong_binders_all_alleles": len(decoy_sb_all),
            "decoy_strong_binder_rate_all_pct": round(100.0 * len(decoy_sb_all) / len(all_rows), 4),
            "decoy_strong_binders_parent_allele": len(decoy_sb_matched),
            "decoy_strong_binder_rate_parent_allele_pct": round(100.0 * len(decoy_sb_matched) / len(decoy_matched), 2),
            "s1_strong_binders": len(vsb),
            "s1_total_predictions": 44332,
            "s1_strong_binder_rate_pct": round(100.0 * len(vsb) / 44332, 4),
        },
        "distributions": {
            "parent_10_median_ic50_nm": round(statistics.median(parent_ic50), 2),
            "s1_74_median_ic50_nm": round(statistics.median(real_ic50_all), 2),
            "decoy_parent_allele_median_ic50_nm": round(statistics.median(decoy_matched_ic50), 2),
            "decoy_all_alleles_median_ic50_nm": round(statistics.median(decoy_all_ic50), 2),
            "decoy_parent_allele_median_rank_pct": round(statistics.median(decoy_matched_rank), 2),
            "decoy_all_alleles_median_rank_pct": round(statistics.median(decoy_all_rank), 2),
        },
        "tests": {
            "parent10_vs_decoys1000_matched_allele_ic50": {
                "ks_D": round(ks_ic50_matched, 4),
                "ks_p": float(f"{p_ks_ic50_matched:.3e}"),
                "mwu_U": round(u_ic50_m, 1),
                "mwu_z": round(z_ic50_m, 3),
                "mwu_p": float(f"{p_mwu_ic50_m:.3e}"),
            },
            "s1_74_vs_decoys9800_all_alleles_ic50": {
                "ks_D": round(ks_ic50_vs74, 4),
                "ks_p": float(f"{p_ks_ic50_vs74:.3e}"),
                "mwu_U": round(u_ic50_74, 1),
                "mwu_z": round(z_ic50_74, 3),
                "mwu_p": float(f"{p_mwu_ic50_74:.3e}"),
            },
            "s1_74_vs_decoys9800_all_alleles_rank": {
                "ks_D": round(ks_rank_vs74, 4),
                "ks_p": float(f"{p_ks_rank_vs74:.3e}"),
            },
        },
        "per_parent": per_parent,
    }
    out_json = RESULTS / "decoy_benchmark_verified.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {out_json}")
    return summary


def run_v4_and_processing() -> dict:
    print("\n=== Scoring v4 candidate epitopes on IEDB (all 19 alleles) ===")
    v4_mhc1 = [
        ("LPFNDGVYF", 9),
        ("RLFRKSNLK", 9),
        ("FPNITNLSPF", 10),
        ("FPNITNLCPF", 10),  # WT control
        ("YLQPRTFLL", 9),
    ]
    v4_mhc2 = [
        ("QTLLALHRSYLTPGD", 15),
        ("VNFNFNGLTGTGVLT", 15),
    ]

    v4_panel = {"mhc_i": {}, "mhc_ii": {}}
    for pep, length in v4_mhc1:
        resp = post_iedb(MHCI_URL, {
            "method": "netmhcpan_ba",
            "sequence_text": f">{pep}\n{pep}\n",
            "allele": ",".join(MHCI_ALLELES),
            "length": ",".join([str(length)] * len(MHCI_ALLELES)),
        })
        strong = []
        best = None
        for r in resp:
            ic50 = float(r["ic50"])
            rank = float(r["percentile_rank"])
            rec = {"allele": r["allele"], "ic50_nm": ic50, "rank_pct": rank}
            if best is None or ic50 < best["ic50_nm"]:
                best = rec
            if ic50 < 50.0 and rank < 0.5:
                strong.append(rec)
        strong.sort(key=lambda x: x["ic50_nm"])
        v4_panel["mhc_i"][pep] = {"best": best, "strong_binders": strong}
        print(f"  MHC-I {pep}: {len(strong)} strong alleles -> {strong}")

    for pep, length in v4_mhc2:
        resp = post_iedb(MHCII_URL, {
            "method": "netmhciipan_ba",
            "sequence_text": f">{pep}\n{pep}\n",
            "allele": ",".join(MHCII_ALLELES),
            "length": str(length),
        })
        strong = []
        best = None
        for r in resp:
            ic50 = float(r["ic50"])
            rank = float(r["rank"])
            rec = {"allele": r["allele"], "ic50_nm": ic50, "rank_pct": rank, "core": r.get("core_peptide", "")}
            if best is None or ic50 < best["ic50_nm"]:
                best = rec
            if ic50 < 50.0 and rank < 1.0:
                strong.append(rec)
        strong.sort(key=lambda x: x["ic50_nm"])
        v4_panel["mhc_ii"][pep] = {"best": best, "strong_binders": strong}
        print(f"  MHC-II {pep}: {len(strong)} strong alleles -> {strong}")

    print("\n=== Running IEDB Proteasomal Processing on v3, v3.1, and v4 ===")
    processing_results = {}
    targets = {
        "v3": [("LPFNDGVYF", "HLA-B*35:01"), ("RLFRKSNLK", "HLA-A*03:01"), ("FPNITNLCPF", "HLA-B*35:01"), ("VLYNSASFSTFK", "HLA-A*03:01")],
        "v3.1": [("LPFNDGVYF", "HLA-B*35:01"), ("RLFRKSNLK", "HLA-A*03:01"), ("FPNITNLCPF", "HLA-B*35:01"), ("VLYNSASFSTFK", "HLA-A*03:01")],
        "v4": [("LPFNDGVYF", "HLA-B*35:01"), ("RLFRKSNLK", "HLA-A*03:01"), ("FPNITNLSPF", "HLA-B*35:01"), ("YLQPRTFLL", "HLA-A*02:01")],
    }
    for cid, seq in CONSTRUCTS.items():
        c_res = []
        for pep, allele in targets[cid]:
            resp = post_iedb(PROC_URL, {
                "method": "netmhcpan",
                "sequence_text": f">{cid}\n{seq}\n",
                "allele": allele,
                "length": str(len(pep)),
                "proteasome": "immuno",
            })
            # Find exact epitope match + top junctional neo-epitope overlapping KKGPGPG / AAY
            ep_row = next((r for r in resp if r["peptide"] == pep), None)
            if ep_row:
                c_res.append({
                    "peptide": pep,
                    "allele": allele,
                    "start": int(ep_row["start"]),
                    "end": int(ep_row["end"]),
                    "proteasome_score": float(ep_row["proteasome_score"]),
                    "tap_score": float(ep_row["tap_score"]),
                    "mhc_score": float(ep_row["mhc_score"]),
                    "processing_score": float(ep_row["processing_score"]),
                    "total_score": float(ep_row["total_score"]),
                    "ic50_nm": float(ep_row["ic50_score"]),
                })
        # Also check junction neo-epitopes overlapping residues 68..80 on HLA-B*35:01 / HLA-A*03:01
        junc_hits = []
        for allele in ("HLA-B*35:01", "HLA-A*03:01"):
            resp = post_iedb(PROC_URL, {
                "method": "netmhcpan",
                "sequence_text": f">{cid}\n{seq}\n",
                "allele": allele,
                "length": "9",
                "proteasome": "immuno",
            })
            for r in resp:
                s, e = int(r["start"]), int(r["end"])
                ic50 = float(r["ic50_score"])
                if not (e < 70 or s > 79) and r["peptide"] != "LPFNDGVYF" and ic50 < 500.0:
                    junc_hits.append({
                        "peptide": r["peptide"],
                        "allele": allele,
                        "start": s,
                        "end": e,
                        "ic50_nm": ic50,
                        "proteasome_score": float(r["proteasome_score"]),
                        "total_score": float(r["total_score"]),
                    })
        processing_results[cid] = {
            "length_aa": len(seq),
            "epitopes": c_res,
            "junction_neoepitopes_ic50_lt_500nm": junc_hits,
        }
        print(f"  {cid}: {len(c_res)} epitopes scored, {len(junc_hits)} junction neo-epitopes (<500 nM)")
        for er in c_res:
            print(f"    {er['peptide']} ({er['allele']}): prot={er['proteasome_score']:.2f}, tap={er['tap_score']:.2f}, proc={er['processing_score']:.2f}, total={er['total_score']:.2f}, ic50={er['ic50_nm']:.1f} nM")

    out = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "v4_epitope_panel": v4_panel,
        "processing_comparison": processing_results,
    }
    out_path = RESULTS / "v4_iedb_verification.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")
    return out


if __name__ == "__main__":
    dec = run_decoy_benchmark()
    print("\n=== DECOY BENCHMARK SUMMARY ===")
    print(json.dumps({k: dec[k] for k in ("counts", "distributions", "tests")}, indent=2))
    run_v4_and_processing()
