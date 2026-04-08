#!/bin/bash
# Moves log files from CondorWorkflows/Logs/<branch>/ into $DATA_DIR/<branch>/Logs/
# Branches are read from all .sub files in AOD/ and Sim/

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOGS_DIR="${SCRIPT_DIR}/Logs"

if [[ -z "${DATA_DIR:-}" ]]; then
    echo "ERROR: DATA_DIR is not set." >&2
    exit 1
fi

# Collect unique branch names from all .sub files
branches=()
while IFS= read -r line; do
    # Trim whitespace
    branch="${line#"${line%%[![:space:]]*}"}"
    branch="${branch%"${branch##*[![:space:]]}"}"
    [[ -n "$branch" ]] && branches+=("$branch")
done < <(grep -h -A100 'queue branch from' "${SCRIPT_DIR}"/**/*.sub \
         | grep -v 'queue branch from' \
         | grep -v '^\s*)' \
         | grep -v '^\s*(' \
         | grep -v '^\s*$' \
         | sort -u)

if [[ ${#branches[@]} -eq 0 ]]; then
    echo "No branches found in .sub files." >&2
    exit 1
fi

echo "Branches found: ${branches[*]}"

for branch in "${branches[@]}"; do
    src="${LOGS_DIR}/${branch}"
    if [[ ! -d "$src" ]]; then
        echo "  [skip] No log directory for branch: ${branch}"
        continue
    fi

    dest="${DATA_DIR}/${branch}/Logs"
    rm -rf "$dest"
    mkdir -p "$dest"

    echo "  Copying logs for ${branch} -> ${dest}"
    cp -v "${src}"/* "${dest}/"
done

echo "Done."
