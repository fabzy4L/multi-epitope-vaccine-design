# Multi-Epitope Vaccine Design Pipeline

**Computational immunoinformatics pipeline for SARS-CoV-2 multi-epitope vaccine design**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Status](https://img.shields.io/badge/status-bioRxiv--ready-green.svg)]()

**Fabian A. Alvarez-Primo, Ph.D.**

---

## Overview

Computational pipeline for designing, scoring and structurally checking multi-epitope peptide vaccine constructs against SARS-CoV-2. It processes 44,332 MHC binding predictions returned by the IEDB Analysis Resource, applies a fixed-threshold scoring framework, and assembles constructs whose junctions are checked with NetChop C-term 3.0.

**Lead construct: v3.1** — 142 amino acids, RS09 TLR4-agonist adjuvant, single KKGPGPG junction confirmed by NetChop C-term 3.0, synthesis gate cleared.

---

## Key Results

> **Correction (2026-10-27).** Earlier versions of this README and of the manuscript reported a
> decoy benchmark with KS p = 6.87 × 10⁻²⁴. That result is withdrawn. The script drew decoy IC50
> and percentile-rank values from `np.random.uniform` over a non-binder range while the real
> epitopes kept their NetMHCpan values, and the score is a deterministic function of those two
> inputs, so the distributions differed by construction and the shuffled sequences did not enter
> the score. `src/decoy_benchmark.py` now requires real IEDB predictions for the decoys and exits
> if they are absent; that submission is pending, so no decoy result is reported here. The earlier
> outputs stay in `results/` with a note at
> [`results/RETRACTED_decoy_benchmark.md`](results/RETRACTED_decoy_benchmark.md). The other counts
> were recomputed from the raw IEDB exports by `src/verify_selectivity.py` and are unchanged apart
> from 44,359 → 44,332, the number of parseable rows in the exports.


| Metric | Value |
|---|---|
| MHC binding predictions processed | 44,332 |
| Strong binders identified | 74 of 44,332 predictions (0.167%), 72 unique peptides |
| Decoy benchmark (real IEDB, 2026-12-26) | Parent 10 median 6.61 nM vs 1,000 shuffled decoys 3,682.74 nM (KS D = 0.924, p = 1.65 × 10⁻⁸; 74 vs 9,800: KS D = 0.961, p = 3.19 × 10⁻⁶¹) |
| Best MHC-I epitope | LPFNDGVYF (HLA-B\*35:01, 4.12 nM) · RLFRKSNLK (HLA-A\*03:01, 4.82 nM) |
| Best MHC-II epitope (in construct) | QTLLALHRSYLTPGD (HLA-DRB1\*15:01, 9.87 nM) · v4 adds VNFNFNGLTGTGVLT (HLA-DRB1\*01:01, 5.35 nM / 6.03 nM live IEDB) |
| AlphaFold mean pLDDT | 36.4 (inconclusive: expected for chimeric construct) |
| RFdiffusion ensemble | 6/6 epitopes viable, mean confidence 0.938 (n=16; VLYNSASFSTFK 0.949) |
| Official IEDB World population coverage | v3.1: 37.84% combined (Class I 23.81%, Class II 18.41%) · v4: 76.09% combined (Class I 66.42%, Class II 28.79%) |
| Constructs | v3.1: 142 aa, 15.1 kDa, pI 10.13, GRAVY −0.147 · v4: 139 aa, 14.6 kDa, pI 10.06, GRAVY −0.151, instability 40.10, 0 Cys |

---

## Lead Construct: v3.1

```
>v3_1_single_kk — 142 aa
MKKLLFAIPLVVPFYSHSGGGSAPPHALSGPGPGQTLLALHRSYLTPGD
GPGPGINITRFQTLLALHRSKKGPGPGLPFNDGVYFAAYRLFRKSNLK
AAYFPNITNLCPFAAYVLYNSASFSTFKGGGSPAPAPGSHHHHHH
```

**Architecture:** `[Signal]-[RS09 adjuvant]-[MHC-II × 2]-[KKGPGPG]-[MHC-I × 4]-[His₆]`

**v3 → v3.1:** An initial construct (v3) contained a KKGPGPGKK double-KK junction (residues 70–78). NetChop C-term 3.0 returned a maximum cleavage probability of 0.948 — above the 0.7 redesign threshold. The trailing KK was removed; v3.1 synthesis gate is cleared.

**Expression note:** pI 10.13 → mammalian expression (HEK293) recommended over *E. coli*.

---

## Pipeline

```
SARS-CoV-2 Spike window (685 aa; canonical P0DTC2 1–685, signal peptide + S1; see the provenance note in METHODOLOGY.md)
    ↓
Sliding-window epitope generation (4,274 candidates)
    ↓
IEDB MHC prediction — NetMHCpan-4.1, NetMHCIIpan-4.0 (44,332 predictions)
    ↓
Statistical scoring (thresholds: IC50 < 50 nM, rank < 0.5%/1.0%)
    ↓
Construct design — RS09 adjuvant, GPGPG/AAY/KK linkers
    ↓
Solubility prescreen (ProtParam — GRAVY, pI, instability)
    ↓
AlphaFold2 structural prediction (ColabFold)
    ↓
RFdiffusion backbone modeling (n=16 ensemble)
    ↓
NetChop proteasomal cleavage validation → v3.1
```

---

## Validation Table

| Property | v1 | v2 | v3 | v3.1 | v4 (Cys-free) |
|---|---|---|---|---|---|
| Length (aa) | 171 | 172 | 144 | 142 | 139 |
| MW (kDa) | 15.0 | 15.1 | 15.3 | 15.1 | 14.6 |
| Theoretical pI (ProtParam) | 9.90 | 9.70 | 10.22 | 10.13 | 10.06 |
| GRAVY | +0.009 | +0.072 | −0.199 | −0.147 | −0.151 |
| Instability index | 46.23 | 41.04 | 41.01 | 42.64 | 40.10 |
| Free cysteines | — | — | 1 | 1 | 0 |
| IEDB World coverage (combined) | — | — | 37.84% | 37.84% | 76.09% |
| NetChop / processing gate | — | — | BLOCKED | CLEARED (edit) | Single KK (IEDB proc checked) |

---

## Quick Start

```bash
git clone https://github.com/fabzy4L/multi-epitope-vaccine-design.git
cd multi-epitope-vaccine-design
pip install -r requirements.txt
```

```python
# Scoring
python src/scoring.py

# Solubility prescreen
python src/solubility_prescreen.py

# NetChop junction analysis (requires NetChop CSV — see src/netchop_analysis.py)
python src/netchop_analysis.py

# Decoy benchmark
python src/decoy_benchmark.py
```

```bash
# Unit tests
pytest tests/ -v
```

---

## Repository Structure

```
src/
  scoring.py                # Combined MHC scoring (log IC50, cysteine + allele diversity penalties)
  validation_tier.py        # ConstructMetadata, DesignFlag, synthesis_cleared()
  solubility_prescreen.py   # GRAVY, pI, instability index
  decoy_benchmark.py        # KS test against composition-matched decoys
  netchop_analysis.py       # Proteasomal cleavage analysis (auto-loads CSV)
  rfdiffusion_analysis.py   # RFdiffusion ensemble scoring

results/
  netchop/                  # NetChop report, cleavage map, predictions CSV
  alphafold/                # ColabFold run: 5 PDB models, score JSON, PAE/pLDDT plots
  figures/                  # Visualizations

tests/
  test_scoring.py           # 9 unit tests — all passing
```

---

## Known Design Flags (v3.1)

| Flag | Severity | Blocks Synthesis | Summary |
|---|---|---|---|
| FLAG_01 | JUSTIFIED | No | VLSFELLHAPATVCG excluded — free Cys13, aggregation risk |
| FLAG_02 | SCORING_ARTIFACT | No | Both MHC-II epitopes target DRB1\*15:01 — same-allele redundancy |
| FLAG_03 | UNDOCUMENTED_GAP | No | HLA-A\*02:01 (~30% global) absent; YLQPRTFLL in pool but excluded |
| FLAG_04 | RESOLVED | No | Double-KK junction redesigned → single KKGPGPG in v3.1 |

---

## Article

**[Advancing Vaccine Design: An AI-Powered Approach to Multi-Epitope SARS-CoV-2 Vaccine Development](ARTICLE_Multi_Epitope_Vaccine_Design.md)**

Covers full methodology, validation results, NetChop redesign rationale, limitations (FLAGS 01–03), and RS09 adjuvant citations.

---

## Related Work

- **[sert-s438t-escitalopram](https://github.com/fabzy4L/sert-s438t-escitalopram)** — Computational pharmacology: AutoDock Vina docking of escitalopram against wild-type and S438T mutant hSERT. Companion to a forthcoming transcriptomics review on MDD/SZ/BD. Shares the same methodological theme: computational prediction + honest accounting of static-model limitations.

---

## References

- Kim E, *et al.* (2025). Long-term immunity of a microneedle array patch of SARS-CoV-2 S1 subunit vaccine with RS09 adjuvant. *Vaccines*, 13(1), 86. https://doi.org/10.3390/vaccines13010086
- Negahdaripour M, *et al.* (2017). Structural vaccinology considerations for in silico designing of a multi-epitope vaccine. *Infect. Genet. Evol.*, 58, 96–109. https://doi.org/10.1016/j.meegid.2017.12.008
- Reynisson B, *et al.* (2020). NetMHCpan-4.1 and NetMHCIIpan-4.0. *Nucleic Acids Res.* https://doi.org/10.1093/nar/gkaa379

---

## Citation

```bibtex
@software{alvarez_primo_2026_vaccine,
  author  = {Alvarez-Primo, Fabian},
  title   = {Multi-Epitope Vaccine Design Pipeline: SARS-CoV-2},
  year    = {2026},
  url     = {https://github.com/fabzy4L/multi-epitope-vaccine-design}
}
```

## License

MIT — see [LICENSE](LICENSE)

## Contact

**Fabian Alvarez-Primo, PhD** — fpalvarez23@gmail.com — [@fabzy4L](https://github.com/fabzy4L)
