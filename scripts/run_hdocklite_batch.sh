#!/usr/bin/env bash
# Dock one or more ligands against the prepared receptors with HDOCKlite.
#
# Why this wrapper exists: the HDOCKlite 2020 binary is Intel Fortran with a
# fixed-length filename buffer. Any long path -- every /mnt/c/Users/... path in
# this repo -- fails with "forrtl: severe (29): file not found" before docking
# starts. Inputs are staged under short names in the Linux filesystem, then
# results are copied back.
#
# Usage: run_hdocklite_batch.sh <receptor_dir> <ligand_dir> <out_dir>
#   receptor_dir: holds r_tlr4.pdb r_mhc1.pdb r_mhc2.pdb r_igg.pdb
#   ligand_dir:   holds l_<tag>.pdb, one per construct
set -uo pipefail
RECDIR="${1:?usage: $0 <receptor_dir> <ligand_dir> <out_dir>}"
LIGDIR="${2:?usage: $0 <receptor_dir> <ligand_dir> <out_dir>}"
OUTROOT="${3:?usage: $0 <receptor_dir> <ligand_dir> <out_dir>}"
HD="${HDOCK_DIR:-$HOME/HDOCKlite-v1.1}"
WORK="$(mktemp -d "$HOME/dockwork.XXXXXX")"
CONC="${CONC:-4}"

trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUTROOT"
cp "$RECDIR"/r_*.pdb "$LIGDIR"/l_*.pdb "$WORK"/

run_one() {
  local cons="$1" rec="$2" d="$WORK/${cons}_${rec}"
  mkdir -p "$d"; cd "$d" || return 1
  cp "$WORK/l_${cons}.pdb" l.pdb; cp "$WORK/r_${rec}.pdb" r.pdb
  "$HD/hdock" r.pdb l.pdb -out H.out > run.log 2>&1
  [ -s H.out ] && "$HD/createpl" H.out top10.pdb -nmax 10 -complex -models >> run.log 2>&1
  local dest="$OUTROOT/${cons}__${rec}"; mkdir -p "$dest"
  cp run.log "$dest/"; cp H.out "$dest/Hdock.out" 2>/dev/null
  for f in model_*.pdb; do [ -e "$f" ] && cp "$f" "$dest/"; done
  echo "done ${cons} vs ${rec}"
}
export -f run_one; export WORK HD OUTROOT

n=0
for lig in "$WORK"/l_*.pdb; do
  cons=$(basename "$lig" .pdb); cons=${cons#l_}
  for recf in "$WORK"/r_*.pdb; do
    rec=$(basename "$recf" .pdb); rec=${rec#r_}
    run_one "$cons" "$rec" &
    n=$((n+1)); [ $((n % CONC)) -eq 0 ] && wait
  done
done
wait
echo "$n runs complete -> $OUTROOT"
