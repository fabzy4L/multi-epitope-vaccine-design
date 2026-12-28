# Module 3: Multi-Epitope SARS-CoV-2 Spike S1 Vaccine Design

Repository: `fabzy4L/multi-epitope-vaccine-design`
Prerequisites: Adaptive immunology (MHC class I vs. class II antigen presentation, proteasome processing), protein sequence analysis, non-parametric statistics (Kolmogorov-Smirnov and Mann-Whitney U tests), and ordinary differential equations (ODEs).

---

## Introduction

Traditional vaccinology relied on isolating, attenuating, or inactivating an entire pathogen before testing empirical formulations in animals. Reverse vaccinology, introduced by Rino Rappuoli (2000), inverted that order: starting from a pathogen's genome or proteome, computational screens identify candidate surface antigens and immunodominant epitopes before a single peptide is synthesized.

Multi-epitope peptide vaccines carry this logic to the sub-protein level. Rather than delivering the full 1,273-residue SARS-CoV-2 Spike glycoprotein (UniProt `P0DTC2`, RefSeq `NC_045512.2`), a chimeric construct stitches together high-affinity cytotoxic T-lymphocyte (CTL, CD8+ / MHC-I) epitopes, helper T-lymphocyte (HTL, CD4+ / MHC-II) epitopes, an innate immune adjuvant, and engineered peptide linkers into a single compact polypeptide of roughly 140 residues.

In practice, reverse-vaccinology papers are easy to do poorly. A common mistake in published in silico vaccine studies is assembling an arbitrary string of epitopes, quoting a single web-server score as proof of efficacy, and skipping negative controls or cleavage checks. This repository teaches the opposite discipline: designing an end-to-end pipeline gated by statistical decoy benchmarks, human-proteome homology exclusion, proteasomal cleavage analysis, local structure folding, protein-protein docking, and mechanistic ODE immune kinetics, while documenting every failure, retraction, and construct revision (`v3` to `v3.1` to `v4`) in the open.

## Purpose

The project tests whether an automated, threshold-gated immunoinformatics pipeline targeting a 685-residue SARS-CoV-2 Spike window (canonical UniProt `P0DTC2` residues 1–685, the signal peptide plus S1; S1 proper is 14–685, 672 aa) can assemble a multi-epitope candidate that satisfies six simultaneous biophysical and immunological constraints in silico:

1. Strong predicted MHC-I and MHC-II binding across diverse human leukocyte antigen (HLA) alleles without collapsing into single-allele redundancy.
2. Statistical separation from matched-allele shuffled decoy peptides evaluated through the same prediction engine.
3. Zero free cysteines (preventing misfolded intermolecular disulfide aggregation during expression) and no sequence similarity ($\ge 60\%$ Hamming identity) to the human proteome (`UP000005640`) to limit autoimmune cross-reactivity.
4. Controlled proteasomal processing so linker junctions do not trigger aberrant fragmentation (NetChop 3.1 cleavage probability $< 0.70$ at engineered junctions).
5. Plausible structural presentation and innate/adaptive receptor engagement (TLR4/MD-2, MHC-I, MHC-II, IgG Fab).
6. Mechanistic prime-boost immune kinetics modeled via a coupled ODE system tracking antigen clearance, T-helper/cytotoxic expansion, and IgM-to-IgG class switching.

Students should pay close attention to how this module treats software discipline: every construct version is tagged with explicit design flags (`FLAG_01` through `FLAG_03`), a flawed synthetic decoy benchmark was formally retracted rather than buried, and every prediction stops short of claiming wet-lab immunogenicity.

## Computational Methods

All results in `multi-epitope-vaccine-design` are computational predictions. No peptide synthesis, MHC binding assay, cell-culture stimulation, or animal immunization has been performed.

### 1. Sliding-Window Epitope Enumeration and MHC Binding Prediction

- **Antigen target (`src/epitope_extraction/create_epitope_files.py`):** A 685-residue Spike window spanning canonical UniProt `P0DTC2` 1–685, the signal peptide plus S1, confirmed against the committed peptides in Audit Checkpoint 4. A 1-aa sliding window generated 3,380 MHC-I candidate peptides (lengths 8–12 aa) and 894 MHC-II candidates (lengths 12, 15, 18, and 20 aa), totaling 4,274 generated peptides.
- **Pan-allelic binding prediction:** Queried through the IEDB web server using `NetMHCpan-4.1` across 11 MHC-I alleles (`HLA-A*01:01`, `*02:01`, `*03:01`, `*24:02`; `B*08:01`, `*35:01`, `*40:01`; `C*06:02`, `*07:01`, `*12:03`, `*15:02`) and `NetMHCIIpan-4.0` across 8 MHC-II alleles (`HLA-DRB1*01:01`, `*03:01`, `*07:01`, `*15:01`; `DRB3*01:01`, `*02:02`; `DRB4*01:01`; `DRB5*01:01`). Local `NetMHCpan-4.2` and `NetMHCIIpan-4.0` binaries are also staged in `tools/netmhc/` (kept out of public git).
- **Filtering and penalized scoring (`src/verify_selectivity.py`, `src/scoring.py`):** Strong binders require $\text{IC}_{50} < 50\text{ nM}$ plus percentile rank $< 0.5\%$ (MHC-I) or $< 1.0\%$ (MHC-II). Composite ranking uses:

$$\text{Score} = \left(\frac{1}{\log_{10}(\text{IC}_{50})}\right)\left(\frac{1}{\text{Rank}}\right) \cdot W_{\text{pop}} \cdot P_{\text{hom}} \cdot P_{\text{div}}$$

with hard exclusion of free cysteine residues and $\ge 60\%$ Hamming identity against human reference proteome `UP000005640`, plus a soft repeat-allele decay penalty (`1.0`, `0.5`, `0.1`). Core scoring logic is verified by 9 unit tests in `tests/test_scoring.py`.

### 2. Decoy Benchmarking and Construct Architecture

- **Real-IEDB decoy test (`src/decoy_benchmark.py`):** Replaced a retracted `2026-10-27` synthetic-IC50 run (`results/RETRACTED_decoy_benchmark.md`) with sequence-shuffled peptides scored through real IEDB predictions, evaluated via two-sample Kolmogorov-Smirnov (KS) and Mann-Whitney U (MWU) tests.
- **Modular construct topology (`src/validation_tier.py`):**

`[Signal MKKLLFAIPLVVPFYSHS] - [GGGS] - [RS09 TLR4 agonist APPHALS] - [GPGPG] - [2x MHC-II joined by GPGPG] - [KKGPGPG or KKGPGPGKK] - [4x MHC-I joined by AAY] - [GGGSPAPAPGS] - [His6]`

- **Physicochemical, antigenicity, coverage, and cleavage gates:**
  - BioPython `ProtParam` (`src/solubility_prescreen.py`) for MW, isoelectric point (pI), GRAVY hydropathicity, and instability index (II).
  - `VaxiJen v2.0` (virus model, threshold 0.4) and `AllerTOP v. 2.0` (`src/antigenicity.py`).
  - `IEDB Population Coverage` (`src/run_population_coverage.py`).
  - DTU `NetChop 3.1` (C-term 3.0 network, cleavage threshold 0.5, mandatory redesign trigger $> 0.7$, `src/netchop_analysis.py`).
  - Codon optimization (JCat / JVirGel) is documented in notes as a future wet-lab step and has not been run.

### 3. Structural Modeling, Docking, and ODE Immune Kinetics

- **Folding and backbone design:** `AlphaFold2` / `ColabFold v1.6.3` (`alphafold2_ptm`, 5 models, 3 recycles; run both remotely and locally on an RTX 5060 GPU via `scripts/run_colabfold_wsl.sh`) plus `RFdiffusion` partial diffusion ($n = 16$ scaffolds on `v3`, `src/rfdiffusion_analysis.py`).
- **Protein-protein docking (`src/docking_prep.py`, `src/docking_analysis.py`, `scripts/run_hdocklite_batch.sh`):** `HDOCKlite v1.1` generating 4,392 total models against four experimental receptors: TLR4/MD-2 (`3FXI`, 3.10 A), HLA-A\*02:01 (`1HHH`, 3.0 A, the coarsest structure in the Madden 1993 series; a higher-resolution HLA-A\*02:01 entry should be substituted if docking is re-run), HLA-DR1 (`1DLH`, 2.80 A), and intact mouse IgG2a immunoglobulin (`1IGT`, 2.8 A; note that `1IGT` is a full antibody rather than an isolated Fab fragment, leaving open which of the two Fab arms each reported ITScorePP contacts).
- **Immune kinetics (`src/ode_immune_simulation.py`):** Because the legacy C-ImmSim web server was unreachable, a local SciPy ODE implementation of a Celada-Seiden compartmental model simulated a three-dose prime-boost schedule (days 1, 28, 56; 100 AU antigen; RS09 TLR4 adjuvant $4\times$ IL-12 boost; 360-day horizon).

### 4. Audit Checkpoints: Real Defects Caught in This Repository

1. **Retracted synthetic decoy benchmark (`results/RETRACTED_decoy_benchmark.md`):** An earlier benchmark compared real IEDB epitopes against synthetically drawn IC50 numbers rather than running shuffled sequences through IEDB. Retracting it and running real IEDB decoys (`results/decoy_benchmark_verified.json`) is a model example of scientific integrity.
2. **HDOCK unit mislabeling (`blkphx-context/docs/handoffs/2026-12-26.md`):** HDOCK outputs dimensionless knowledge-based ITScorePP scores (typically $-200$ to $-400$), NOT thermodynamic binding free energies in kcal/mol. An earlier parser bug also distorted confidence values, and two legacy scripts (`src/docking_prep.py`, `src/structural_analysis/structural_validator.py`) still emit retired `< -8 kcal/mol` gates. Students must never equate empirical docking scores with kcal/mol.
3. **225-peptide extraction discrepancy (`ARTICLE_Multi_Epitope_Vaccine_Design.md:33-36`):** Of 4,274 generated peptides, 4,049 unique peptides (44,332 allele-peptide rows) appeared in the IEDB export, leaving 225 peptides whose fate the export does not record. The leading explanation is that they are 12-mers generated into both the MHC-I and the MHC-II set and therefore deduplicated once; 12 is the only length the two sets share, which is what makes it the first hypothesis to test. A second observation sharpens the test: a 1-residue window at lengths 12, 15, 18 and 20 over 685 residues would yield $674 + 671 + 668 + 666 = 2{,}679$ MHC-II candidates, so the committed 894 reflects a narrower generation step than the text describes, and pinning that step down is what closes both numbers at once. **Proposed method:** regenerate the census from the window with the per-length counts written out, then compare set membership directly rather than by subtraction. Both figures then become derived quantities with a visible derivation.
4. **Provenance recovered from the output, and the method that makes it routine.** The screen ran on canonical Spike. Three independent checks agree: the committed batch files carry **53** peptides with the native `RRAR` furin motif (`TQTNSPRRAR` = canonical 676–685) and **none** with the `GSAS` of a prefusion-stabilized construct; the MHC-I total closes exactly on a 685-residue canonical window ($678 + 677 + 676 + 675 + 674 = 3{,}380$); and every lead epitope maps to canonical `P0DTC2`. The window is `P0DTC2` 1–685, the signal peptide plus S1 (S1 proper is 14–685, 672 aa, so the length and the label are worth stating separately). The audit also found a second 685-residue window in the same directory, `sars_cov2_s1_domain.fasta`, cut from PDB `6XM4`: it starts at canonical 14, runs to 698, and carries `GSAS` at `682–685` — three substitutions (`R682G`, `R683S`, `R685S`; `A684` unchanged) and no other mismatch. `create_epitope_files.py:57` names that file as its default, so the two windows are easy to confuse on a reading of the code alone, and only the peptides distinguish them. **Proposed method:** pass the input explicitly and write its path, SHA-256 and date beside the results, so the next reader confirms the window in one line instead of reconstructing it. This is the general lesson of the checkpoint: an analysis is reproducible when its inputs are addressable, and a default argument is not a record.
5. **Single-sequence AlphaFold2 overinterpretation:** Because a chimeric multi-epitope fusion is synthetic and has virtually no natural homologs (MSA depth $n = 3$), AlphaFold2 returns low pLDDT ($36.41$–$38.1$) and pTM ($0.26$). Low pLDDT on a concatenated synthetic peptide with flexible `GGGS`/`GPGPG` linkers indicates lack of evolutionary co-variation and intrinsic disorder, not proof that individual epitopes fail to bind MHC grooves.

## Theory Behind It

### 1. Antigen Processing and MHC Presentation

Cytotoxic CD8+ T cells recognize short intracellular peptides (typically 8–11 aa) cleaved by the 26S proteasome/immunoproteasome, transported into the endoplasmic reticulum by TAP, and loaded onto MHC class I molecules whose closed peptide-binding groove anchors the peptide N- and C-termini at conserved anchor pockets (positions P2 and P$\Omega$). Helper CD4+ T cells recognize longer extracellular peptides (typically 12–20 aa) processed in endolysosomes and loaded onto MHC class II molecules, whose open-ended groove accommodates flanking overhangs around a 9-mer binding core.

In `v3` of this construct, the dibasic `KKGPGPGKK` linker introduced a predicted NetChop cleavage probability of $0.9476$ at `K77` (60 total sites), risking premature cleavage inside the junction. Removing the trailing `KK` to form `KKGPGPG` in `v3.1` and `v4` collapsed cleavage at `G76` to $0.037$ (`v3.1`) and $0.039$ (`v4`), illustrating how single-residue linker edits govern processing fidelity.

### 2. From Classical SVMs to Pan-Allelic Neural Networks

Chapter 9 of Tsai and Ng (2017, on this laptop) presents T-cell epitope prediction using Support Vector Machines combined with Choquet fuzzy integrals trained on allele-specific peptide subsets. That approach illustrates two foundational ideas: encoding amino acid physicochemical descriptors into feature vectors and aggregating nonlinear interaction terms. However, allele-specific SVMs fail on the thousands of human HLA alleles with sparse or zero binding data.

Modern pan-allelic models such as `NetMHCpan-4.1` (Reynisson et al., 2020) and `NetMHCIIpan-4.3` (Nilsson et al., 2023) solve this by feeding both the peptide sequence and a 34-residue "pseudo-sequence" of polymorphic MHC pocket-lining residues into an artificial neural network trained jointly on in vitro binding affinity (BA) and mass-spectrometry eluted ligand (EL) data. In practice, EL training captures endogenous antigen processing (proteasome cleavage, TAP transport, and stability), not just thermodynamic affinity. Even so, rank percentiles (`%Rank`) rather than raw predicted $\text{IC}_{50}$ values remain necessary because different HLA alleles exhibit wide differences in baseline binding score distributions.

### 3. HLA Population Coverage Combinatorics

Because human HLA loci (*HLA-A, -B, -C, -DRB1, -DP, -DQ*) are polygenic and highly polymorphic, a vaccine restricted to two or three alleles leaves most of the global population unprotected. Under Hardy-Weinberg equilibrium, if allele frequencies at locus $l$ for alleles covered by the vaccine sum to $p_l$, the probability that an individual carries at least one covered allele at locus $l$ is $1 - (1 - p_l)^2$. Combining independent loci multiplies the uncovered probabilities:

$$P_{\text{covered}} = 1 - \prod_{l} (1 - p_l)^2$$

This explains the jump between `v3.1` and `v4`: `v3.1` suffered from `DRB1*15:01` redundancy across both MHC-II epitopes (`FLAG_02`) and omitted the globally prevalent `HLA-A*02:01` allele (`FLAG_03`), capping predicted world coverage at $37.84\%$. Replacing those slots in `v4` with `YLQPRTFLL` (`A*02:01`, 4.30 nM; `B*08:01`, 19.89 nM) and `VNFNFNGLTGTGVLT` (`DRB1*01:01`, 6.03 nM) more than doubled predicted world coverage to $76.09\%$ ($87.21\%$ in Europe).

### 4. Mechanistic ODE Modeling of Prime-Boost Immunity

Rather than treating immune simulation as a black-box web graphic, `src/ode_immune_simulation.py` models coupled population dynamics across antigen $A(t)$, antigen-presenting cells, helper T cells ($T_H$), cytotoxic T cells ($T_C$), cytokines (IL-12, IFN-$\gamma$, IL-2), memory B cells, and antibody isotypes (IgM, IgG1, IgG2):

$$\frac{dT_H}{dt} = \alpha_H \, \text{APC}_{\text{act}} \, \frac{T_H}{K_H + T_H} - \delta_H T_H, \qquad \frac{d\text{IgG}}{dt} = k_{\text{switch}} B_{\text{plasma}} - \delta_{\text{IgG}} \text{IgG}$$

An ODE model cannot predict exact human antibody titers in $\mu\text{g/mL}$ (hence all outputs are expressed in arbitrary units, AU), yet it forces students to verify qualitative dynamical properties: primary IgM dominance, secondary anamnestic IgG amplification after day-28 and day-56 boosts, and Th1-skewed IgG2/IgG1 polarization under TLR4-driven IL-12 signaling.

## Conclusion

The `multi-epitope-vaccine-design` repository tracks an explicit, falsifiable progression across three construct generations (all values predicted in silico; MHC binding predictions generated via IEDB `NetMHCpan-4.1` and `NetMHCIIpan-4.0`, whereas Theory and Current State of the Field also discuss `NetMHCIIpan-4.3`):

| Metric | Construct `v3` | Construct `v3.1` (Audited Lead) | Construct `v4` (Cysteine-Free Broad-HLA Proposal) |
|---|---|---|---|
| Length / MW | 144 aa / 15.3 kDa | 142 aa / 15.07 kDa | 139 aa / 14.613 kDa |
| Isoelectric point (pI) / GRAVY / Instability Index | 10.22 / $-0.199$ / 41.01 | 10.13 / $-0.147$ / 42.64 | 10.06 / $-0.151$ / 40.10 |
| Free Cysteine count | 1 (`FLAG_01`) | 1 (`FPNITNLCPF`, `FLAG_01`) | 0 (Cys-to-Ser `FPNITNLSPF`, resolved) |
| NetChop 3.1 junction status | BLOCKED (`K77` = 0.9476, 60 sites) | PASS (`G76` = 0.037, 59 sites) | PASS (`G76` = 0.039, 52 sites; IEDB processing $0.30 \to 1.19$) |
| IEDB World Coverage (Combined / I / II) | Not finalized | 37.84% (I: 23.81%, II: 18.41%) | 76.09% (I: 66.42%, II: 28.79%; Europe 87.21%) |
| VaxiJen v2.0 / AllerTOP v. 2.0 | Pending | 0.2592 construct (4/6 epitopes $\ge 0.4$, max 1.3964) / NON-ALLERGEN | Pending verification |
| AlphaFold2 mean pLDDT | 36.41 (pTM 0.26, MSA $n=3$) | 38.1 (RTX 5060 single-seq) | 36.1 (RTX 5060 single-seq) |
| HDOCKlite top scores (dimensionless ITScorePP) | TLR4 $-287.59$, MHC-I $-283.83$, MHC-II $-327.22$, IgG2a (`1IGT`) $-331.36$ | TLR4 $-326.13$, MHC-I $-286.05$, MHC-II $-258.99$, IgG2a (`1IGT`) $-313.22$ | TLR4 $-297.35$, MHC-I $-274.59$, MHC-II $-268.74$, IgG2a (`1IGT`) $-353.01$ |

Key statistical and dynamical checkpoints:

- **Selectivity:** From 44,332 IEDB rows (4,049 unique peptides, 19 alleles), 74 strong binders passed ($0.167\%$; 44 MHC-I, 30 MHC-II; 72 unique). Against 1,000 matched-allele shuffled decoys (median $3,682.74\text{ nM}$), the 10 parent epitopes (median $6.61\text{ nM}$) separated cleanly (KS $D = 0.924$, $p = 1.651 \times 10^{-8}$; MWU $p = 9.898 \times 10^{-8}$). Against 9,800 all-allele decoys (median $12,111.38\text{ nM}$), all 74 binders from the window (median $23.54\text{ nM}$) separated with KS $D = 0.9613$ ($p = 3.193 \times 10^{-61}$).
- **RFdiffusion (`v3`, $n = 16$):** 6/6 epitopes retained geometric accessibility (mean confidence 0.938).
- **ODE kinetics (`v3.1`):** Predicted peaks at IgM 1,536.24 AU (day 40), IgG 3,351.59 AU (day 69, IgG2/IgG1 ratio 2.75), IFN-$\gamma$ 278.59 AU, IL-2 103.18 AU, IL-12 34.77 AU, $T_H$ 115.64 AU, and $T_C$ 66.59 AU.
- **Open engineering limits:** High pI ($> 10$) favors mammalian expression (HEK293/CHO) over *E. coli* inclusion-body refolding; `v4` still requires VaxiJen, AllerTOP v. 2.0, ToxinPred, and RFdiffusion evaluation; and no wet-lab ELISpot, MHC tetramer binding, or neutralization assay has been run.

### Student Exercises (Without AI Doing the Work)

1. **Population coverage by hand:** Using published allele frequencies for `HLA-A*02:01`, `HLA-A*03:01`, and `HLA-B*35:01`, compute the theoretical Class I coverage jump between `v3.1` and `v4` assuming Hardy-Weinberg equilibrium and compare against IEDB's 23.81% vs. 66.42% output.
2. **Decoy pipeline audit:** Generate 500 dinucleotide- or amino-acid-composition-preserved shuffles of the 6 `v4` epitopes, check whether any accidentally trigger a $\ge 60\%$ Hamming hit against human proteome sequences, and derive why composition-matched shuffles are a stricter null model than uniform random peptides.
3. **ODE sensitivity analysis:** Vary the RS09 IL-12 multiplier ($1\times$ to $8\times$) and antigen clearance rate in `src/ode_immune_simulation.py` to find the parameter regime where IgG2/IgG1 flips below 1.0, and state which biological assumptions are unidentifiable without experimental titers.
4. **Recover an input from its output, then make the recovery unnecessary.** Given only the committed peptide files in `src/epitope_extraction/epitope_files_for_iedb/batch_submission_files/`, determine which of the repository's two 685-residue windows produced them. Align both candidate FASTAs against canonical `P0DTC2` to find the frame offset and the three `GSAS` substitutions in one of them, then count `RRAR` and `GSAS` across the peptides and state what the counts establish. Confirm it a second way by reconstructing the MHC-I total from the window length. Then write the two or three lines of provenance the repository would store so that the question is answered by reading rather than by inference, and explain why a default argument in the extraction script does not serve that purpose.

## Current State of the Field

Classical SVM and PSSM epitope predictors (such as Tsai & Ng 2017 Ch. 9) have been superseded by deep-learning pan-allelic models trained on hundreds of thousands of immunopeptidomics (LC-MS/MS eluted ligand) observations (`NetMHCpan-4.1/4.2`, `NetMHCIIpan-4.3`, `MHCflurry 2.0`, `MixMHCpred`). Beyond binding alone, structure-based vaccine design (Graham, Gilman, & McLellan, 2019) showed during COVID-19 that stabilizing prefusion viral conformations (such as the 2P proline mutations in Spike mRNA vaccines) elicits far stronger neutralizing antibody responses than unstructured linear peptides.

The hardest remaining bottleneck in computational immunology is not peptide-MHC binding, which models predict reliably, but T-cell receptor (TCR) recognition and in vivo immunogenicity. Brlek et al. (2026, *Front. Genet.*) review contemporary transformer and multi-modal peptide cancer vaccine pipelines and flag high false-positive rates, biased training corpora, and the fact that prediction only pays off when coupled to wet-lab assays. Taking a major step toward that bottleneck, Woods et al. (2026, *Science Advances*) applied AlphaFold 3 to predict full MHC:peptide:TCR ternary structures across $>9,000$ TCRs, $>1,000$ epitopes, and $>70$ MHC class I/II alleles, extracting structural features that achieved median AUC $0.81\text{–}0.92$ on previously unseen epitopes. Even at AUC 0.85, however, computational pipelines rank candidates for experimental triage rather than proving human immunogenicity.

## References

### A. Books and Papers Already in Your Library

- **Immunology fundamentals:** Lydyard, Whelan, & Fanger, *Instant Notes in Immunology* (iCloud: `Documents\Books\Instant Notes in Immunology.pdf`).
- **Historical vs. modern epitope prediction:** Tsai, J. J. P., & Ng, K.-L. (2017), *Computational Methods with Applications in Bioinformatics Analysis*, Ch. 9 ("Choquet integral algorithm for T-cell epitope prediction using support vector machine") (Local: `Documents\Computational-Methods-With-Applications-In-Bioinformatics-Analysis.pdf`); Kim, Y. et al. (2009), *Derivation of an amino acid similarity matrix for peptide:MHC binding and its application as a Bayesian prior*, *BMC Bioinformatics* 10:394 (iCloud: `Omicslogic\1471-2105-10-394.pdf`).
- **COVID-19 vaccine immunology and subunit design:** Heinz & Stiasny (2021), *Distinguishing features of current COVID-19 vaccines*, *npj Vaccines* 6:104 (iCloud: `MISC\s41541-021-00369-6.pdf`); *Rational design of multimeric based subunit vaccine* (iCloud: `MISC\1-s2.0-S1567134821000927-main.pdf`); *Handbook of Biologically Active Peptides* (iCloud: `Professional Expertise\Handbook of Biologically Active Peptides\`).
- **Statistical learning, ODEs, and RFdiffusion:** James et al., *ISLP* (Google Drive: `Research\Bioinformatics_ML_and_Stats\`); Eason et al., *Instant Notes in Mathematics and Statistics for Life Scientists* (iCloud: `Documents\Books\`); Watson et al. (2023), *RFdiffusion* (Google Drive & iCloud).
- **2026 curated literature notes:** `study-vault/notes/sources/ai-peptide-cancer-vaccine-design.md` (Brlek et al., 2026); `study-vault/notes/sources/alphafold3-tcr-specificity.md` (Woods et al., 2026).

### B. Primary Literature Cited in `multi-epitope-vaccine-design`

1. Reynisson, B., Alvarez, B., Paul, S., Peters, B., & Nielsen, M. (2020). NetMHCpan-4.1 and NetMHCIIpan-4.0: improved predictions of MHC antigen presentation by concurrent motif deconvolution and integration of MS MHC eluted ligand data. *Nucleic Acids Res.*, 48(W1), W449–W454. DOI: `10.1093/nar/gkaa379`.
2. Yan, Y., Zhang, D., Zhou, P., Li, B., & Huang, S.-Y. (2017). HDOCK: a web server for protein-protein and protein-DNA/RNA docking based on a hybrid strategy. *Nucleic Acids Res.*, 45(W1), W365–W373.
3. Jumper, J., Evans, R., Pritzel, A., et al. (2021). Highly accurate protein structure prediction with AlphaFold. *Nature*, 596, 583–589.
4. Mirdita, M., Schutze, K., Moriwaki, Y., Heo, L., Ovchinnikov, S., & Steinegger, M. (2022). ColabFold: making protein folding accessible to all. *Nat. Methods*, 19, 679–682.
5. Kim, et al. (2025), *Vaccines* 13(1):86; Negahdaripour, M., et al. (2017), *Infect. Genet. Evol.* 58:96–109 (adjuvant and linker design).
6. Saini, S. K., et al. (2021), *Sci. Immunol.*; Grifoni, A., et al. (2020), *Cell*; Tarke, A., et al. (2021), *Cell Rep. Med.*; Shomuradova, A. S., et al. (2020), *Immunity* (experimental SARS-CoV-2 T-cell epitope benchmarks).
7. Perelson, A. S., & Weisbuch, G. (1997). Immunology for physicists. *Rev. Mod. Phys.*, 69, 1219–1267; Carneiro, J., et al. (1996); Antia, R., et al. (2005); Pappalardo, F., et al. (2016) (ODE immune kinetics).

### C. Supplemental External Textbooks and 2020–2026 Field References

8. Rappuoli, R. (2000). Reverse vaccinology. *Curr. Opin. Microbiol.*, 3(5), 445–450. DOI: `10.1016/S1369-5274(00)00119-3`.
9. Graham, B. S., Gilman, M. S. A., & McLellan, J. S. (2019). Structure-based vaccine antigen design. *Annu. Rev. Med.*, 70, 91–104. DOI: `10.1146/annurev-med-121217-094234`.
10. O'Donnell, T. J., Rubinsteyn, A., & Laserson, U. (2020). MHCflurry 2.0: improved pan-allele prediction of MHC class I-presented peptides by incorporating antigen processing. *Cell Systems*, 11(1), 42–48. DOI: `10.1016/j.cels.2020.06.010`.
11. Nilsson, J. B., Kaabinejadian, S., Yari, H., et al. (2023). Accurate prediction of HLA class II antigen presentation across all loci using tailored data acquisition and refined machine learning (NetMHCIIpan-4.3). *Science Advances*, 9. DOI: `10.1126/sciadv.adj6367`.
12. Brlek, P., Kolic, J., Bulic, L., Skaro, V., & Primorac, D. (2026). Artificial intelligence in peptide cancer vaccine design: from neoantigen discovery to immunogenicity prediction. *Front. Genet.*, 17, 1875066. DOI: `10.3389/fgene.2026.1875066`.
13. Woods, L. J., Neff, B., Lahouel, K., et al. (2026). General prediction of T cell receptor antigen specificity from sequence using AlphaFold 3. *Science Advances*, 12(44), eaef5674. DOI: `10.1126/sciadv.aef5674`.
14. Murphy, K., Weaver, C., & Berg, L. (2022). *Janeway's Immunobiology* (10th ed.). W. W. Norton. (Gap filler: proteasome, TAP, MHC polymorphism, and germinal center kinetics).
