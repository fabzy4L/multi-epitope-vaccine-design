#!/usr/bin/env bash
# Fold constructs with ColabFold on the local GPU, from WSL.
#
# Why this wrapper exists: colabfold_batch sets TF_FORCE_UNIFIED_MEMORY=1, and
# WSL2's CUDA driver cannot honour unified-memory oversubscription. JAX then
# fails a descending series of allocations (31.7 GB, 28.6 GB, ...) and silently
# falls back to host RAM, where a 142 aa monomer takes minutes per model
# instead of ~1.4 s. The failure prints only warnings, never an error.
#
# Usage: run_colabfold_wsl.sh <input.fasta> <output_dir>
set -uo pipefail
FASTA="${1:?usage: $0 <input.fasta> <output_dir>}"
OUT="${2:?usage: $0 <input.fasta> <output_dir>}"
CFB="${COLABFOLD_BIN:-$HOME/miniforge3/envs/fold/bin/colabfold_batch}"

export PATH=/usr/lib/wsl/lib:$PATH
export TF_FORCE_UNIFIED_MEMORY=0
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export XLA_PYTHON_CLIENT_ALLOCATOR=platform
unset XLA_PYTHON_CLIENT_MEM_FRACTION

# Linked-epitope chimeras have no homologous family; a full MMseqs2 MSA gives
# the same pLDDT as single-sequence (36.4 vs 36.1-38.1 here), so it is not
# worth the public server queue.
"$CFB" --model-type alphafold2_ptm --msa-mode single_sequence \
       --num-recycle 3 --num-models 5 "$FASTA" "$OUT"
rc=$?
echo "colabfold exit $rc; $(ls -1 "$OUT"/*.pdb 2>/dev/null | wc -l) pdb files"
exit $rc
