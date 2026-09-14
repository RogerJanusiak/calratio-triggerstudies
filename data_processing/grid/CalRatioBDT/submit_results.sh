#!/bin/bash
# Results-set replication: first 100,000 events of every signal + background
# sample, tagged user.<nickname>.crbdt.<VERSION>.results.<label>.<STAMP>.
#
# Usage:
#   export RDO_BKG_DS="mc23_13p6TeV:mc23_13p6TeV.<...minbias RDO...>"  # required, see submit_common.sh
#   ./submit_results.sh
#   KIND_FILTER=background ./submit_results.sh
#   DRY_RUN=1 ./submit_results.sh     # build + print prun commands, don't submit
set -eo pipefail
MODE="results"
MAX_EVENTS="100000"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/submit_common.sh"
run_all_samples
