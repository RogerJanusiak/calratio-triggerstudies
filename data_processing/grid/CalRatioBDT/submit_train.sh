#!/bin/bash
# Train-set replication: first 20,000 events of every signal + background
# sample, tagged user.<nickname>.crbdt.<VERSION>.train.<label>.<STAMP>.
#
# Usage:
#   export RDO_BKG_DS="mc23_13p6TeV:mc23_13p6TeV.<...minbias RDO...>"  # required, see submit_common.sh
#   ./submit_train.sh                 # both signal and background
#   KIND_FILTER=signal ./submit_train.sh
#   DRY_RUN=1 ./submit_train.sh       # build + print prun commands, don't submit
set -eo pipefail
MODE="train"
MAX_EVENTS="20000"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/submit_common.sh"
run_all_samples
