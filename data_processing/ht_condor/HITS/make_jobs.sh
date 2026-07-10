#!/bin/bash
# ---------------------------------------------------------------------------
# Generates the HTCondor queue table for HITStoAOD.sub.
#
# For each branch, HITS and RDO (background) files are paired 1:1 by sorted
# filename order, and one job line is emitted per (branch, HITS, RDO):
#
#     <branch> <hits_file> <rdo_bkg_file> <tag>
#
# <tag> is the HITS file's sequence number (e.g. 005066) so each job's output
# AOD can be told apart. Because pairing is 1:1, both directories must contain
# the same number of *.pool.root* files.
#
# Usage: make_jobs.sh <HITS_DIR> <RDO_DIR> <branch> [<branch> ...]
# ---------------------------------------------------------------------------
set -eu
shopt -s nullglob

hits_dir="${1:?need HITS_DIR as first argument}"
rdo_dir="${2:?need RDO_DIR as second argument}"
shift 2
branches=("$@")

if [ "${#branches[@]}" -eq 0 ]; then
  echo "make_jobs.sh: no branches given" >&2
  exit 1
fi

# Bash pathname expansion returns matches already sorted, which gives the 1:1
# pairing order between the two directories.
hits_files=( "${hits_dir}"/*.pool.root* )
rdo_files=( "${rdo_dir}"/*.pool.root* )

if [ "${#hits_files[@]}" -eq 0 ]; then
  echo "make_jobs.sh: no *.pool.root* files found in ${hits_dir}" >&2
  exit 1
fi
if [ "${#hits_files[@]}" -ne "${#rdo_files[@]}" ]; then
  echo "make_jobs.sh: 1:1 pairing needs equal file counts, but found" \
       "${#hits_files[@]} HITS and ${#rdo_files[@]} RDO files" >&2
  exit 1
fi

for branch in "${branches[@]}"; do
  for i in "${!hits_files[@]}"; do
    hits="${hits_files[$i]}"
    rdo="${rdo_files[$i]}"
    base="$(basename "$hits")"
    if [[ "$base" =~ _([0-9]+)\.pool\.root ]]; then
      tag="${BASH_REMATCH[1]}"
    else
      # Fallback: use the whole basename (minus the pool.root suffix) as tag.
      tag="${base%.pool.root*}"
      tag="${tag//./_}"
    fi
    printf '%s %s %s %s\n' "$branch" "$hits" "$rdo" "$tag"
  done
done
