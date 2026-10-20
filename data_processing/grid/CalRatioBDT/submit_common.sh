#!/bin/bash
# ---------------------------------------------------------------------------
# submit_common.sh — shared logic for the CalRatio BDT HITS->AOD grid
# replication. Sourced by submit_train.sh and submit_results.sh, which only
# differ in MAX_EVENTS and the "train"/"results" tag.
#
# This is the same pattern as ../HITS/submit.sh (prun, --useAthenaPackages,
# one submission per custom Athena build, HITS paired with a secondary
# pileup RDO_BKG dataset), generalized to loop over every sample in
# samples.py instead of a single hardcoded HITS_DS.
#
# Every sample is pinned to the mc23a campaign (s4159) — see the docstring
# in samples.py for why. Do not add s4162/s4369 samples here without also
# switching RDO_BKG_DS and the Campaigns.MC23* preInclude to match, or you
# will reproduce the EventInfoOverlay exeError 65 beamspot-mismatch bug.
#
# Naming scheme (so Rucio datasets are easy to filter by attempt):
#   outDS = user.<nickname>.crbdt.<VERSION>.<MODE>.<label>.<STAMP>/
#   e.g.    user.rjanusia.crbdt.01.train.JZ4.20260914_101500/
# Bump VERSION for a new attempt; MODE is fixed per script (train/results).
# ---------------------------------------------------------------------------
set -eo pipefail

VERSION="${VERSION:-01}"
NICKNAME="${NICKNAME:-$(whoami)}"
NCORE="${NCORE:-8}"
PAIRS_PER_JOB="${PAIRS_PER_JOB:-1}"   # HITS files per job, matched 1:1 to RDO_BKG files
RDO_MATCH="${RDO_MATCH:-}"
BRANCH="${BRANCH:-trigger_options}"   # Athena branch (built in ${ATHENA_DIR}/<branch>; see case in submit_sample)
KIND_FILTER="${KIND_FILTER:-}"        # "signal", "background", or empty for both
STAMP="$(date +%Y%m%d_%H%M%S)"

# --- Required inputs that could NOT be resolved from this session ----------
# The AMI MCP tool needed an x509 identity linked in the gateway to trace
# each DAOD back to its parent HITS dataset, and that link was never done —
# see resolve_datasets.py's docstring. Run that script on-site first.
RESOLVED_JSON="${RESOLVED_JSON:-${SCRIPT_DIR:-.}/resolved_datasets.json}"

# The pileup overlay background. Unlike HITS_DS (one per sample), this is a
# single dataset shared by every job in the task, same as ../HITS/submit.sh.
# It must be an official mc23a (s4159) low-mu minbias RDO consistent with
# CONDTAG/GEOTAG below — this was NOT verified against AMI either. Look one
# up with (e.g.) `rucio list-dids mc23_13p6TeV:mc23_13p6TeV.*minbias*RDO*`
# filtered to an s4159 tag, or via the AMI web UI, and set it here or via env.
RDO_BKG_DS="${RDO_BKG_DS:?Set RDO_BKG_DS to an mc23a (s4159) minbias pileup RDO dataset before submitting — see comment above}"

# Same trigger tags/conditions as ../HITS/submit.sh (mc23a).
CONDTAG='OFLCOND-MC23-SDR-RUN3-11-02'
GEOTAG='ATLAS-R3S-2021-03-02-00'

RELEASE="Athena,24.0.132"
PLATFORM="x86_64-el9-gcc13-opt"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ATHENA_DIR="${ATHENA_DIR:-$(cd "${SCRIPT_DIR}/../../../../Athena" && pwd)}"

LOG_FILE="${SCRIPT_DIR}/submit_${MODE}_${STAMP}.log"
exec > >(tee -a "${LOG_FILE}") 2>&1
echo "submit_common.sh: MODE=${MODE} MAX_EVENTS=${MAX_EVENTS} VERSION=${VERSION} logging to ${LOG_FILE}"

export ATLAS_LOCAL_ROOT_BASE=/cvmfs/atlas.cern.ch/repo/ATLASLocalRootBase
export ALRB_localConfigDir="${HOME}/localConfig"

# Same chain list as ../HITS/submit.sh — keep these in sync.
chains=(
  HLT_j0_L1jJ160
  HLT_j30_momemfrac006_calratio_L1jJ160
  HLT_j30_momemfrac008_calratio_L1jJ160
  HLT_j30_momemfrac024_calratio_L1jJ160
  HLT_j30_CLEANllp_momemfrac006_calratio_L1jJ160
  HLT_j30_CLEANllp_momemfrac008_calratio_L1jJ160
  HLT_j30_CLEANllp_momemfrac024_calratio_L1jJ160
  HLT_j30_momemfrac006_calratio_notrack_L1jJ160
  HLT_j30_momemfrac008_calratio_notrack_L1jJ160
  HLT_j30_momemfrac024_calratio_notrack_L1jJ160
  HLT_j30_CLEANllp_momemfrac006_calratio_notrack_L1jJ160
  HLT_j30_CLEANllp_momemfrac008_calratio_notrack_L1jJ160
  HLT_j30_CLEANllp_momemfrac024_calratio_notrack_L1jJ160
  HLT_j30_momemfrac008_calratiovar_roiftf_preselj20emf8_L1jJ160
  HLT_j30_momemfrac008_calratiovar_notrack_roiftf_preselj20emf8_L1jJ160
  HLT_j30_CLEANllp_momemfrac008_calratiovar_roiftf_preselj20emf8_L1jJ160
  HLT_j30_momemfrac006_L1jJ160
  HLT_j30_momemfrac008_L1jJ160
  HLT_j30_CLEANllp_momemfrac006_L1jJ160
)
triggerChains=""
for c in "${chains[@]}"; do triggerChains+="'${c}',"; done
triggerChains="${triggerChains%,}"
TRIGCFG="ConfigFlags.Trigger.triggerMenuSetup='Dev_pp_run3_v1';ConfigFlags.Trigger.AODEDMSet='AODFULL';ConfigFlags.Trigger.selectChains=[${triggerChains}];"

ensure_grid_proxy() {
  export X509_USER_PROXY="${HOME}/x509proxy"
  (
    set +e
    source "${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh"
    lsetup rucio
    if voms-proxy-info -exists -valid 1:00 -file "${X509_USER_PROXY}" >/dev/null 2>&1; then
      echo "submit_common.sh: reusing valid grid proxy at ${X509_USER_PROXY}"
    else
      echo "submit_common.sh: no valid grid proxy — creating one (enter your grid passphrase)"
      voms-proxy-init -voms atlas -valid 96:00 -out "${X509_USER_PROXY}" \
        || { echo "submit_common.sh: voms-proxy-init failed" >&2; exit 1; }
    fi
  ) || exit 1
}

# --- Submit one sample -------------------------------------------------------
submit_sample() {
  local kind="$1" label="$2" hits_ds="$3"

  local bdir
  case "${BRANCH}" in
    trigger_options)   bdir="${ATHENA_DIR}/trigger_options" ;;
    base_monitoring)   bdir="${ATHENA_DIR}/base_build" ;;
    pileup_monitoring) bdir="${ATHENA_DIR}/pileup_build" ;;
    *) echo "submit_common.sh: unknown BRANCH '${BRANCH}' — add it to submit_sample()'s case" >&2; return 1 ;;
  esac
  local setup="${bdir}/${PLATFORM}/setup.sh"
  if [ ! -f "${setup}" ]; then
    echo "submit_common.sh: '${setup}' not found — is ${BRANCH} compiled?" >&2
    return 1
  fi

  local outDS="user.${NICKNAME}.crbdt.${VERSION}.${MODE}.${label}.${STAMP}/"
  local outFile="AOD.crbdt.${VERSION}.${MODE}.${label}.pool.root"

  local bkg_spec="BKG:${PAIRS_PER_JOB}:${RDO_BKG_DS#*:}"
  if [ -n "${RDO_MATCH}" ]; then
    bkg_spec="${bkg_spec}:${RDO_MATCH}"
  fi

  local EXEC="Reco_tf.py \
--CA 'default:True' \
--inputHITSFile=%IN \
--inputRDO_BKGFile=%BKG \
--outputAODFile=${outFile} \
--maxEvents=${MAX_EVENTS} \
--multithreaded=True \
--preInclude 'all:Campaigns.MC23a' \
--preExec \"all:${TRIGCFG}\" \
--postInclude 'default:PyJobTransforms.UseFrontier' \
--skipEvents=0 \
--autoConfiguration=everything \
--conditionsTag=${CONDTAG} \
--geometryVersion=${GEOTAG} \
--runNumber=601237 \
--digiSeedOffset1=232 \
--digiSeedOffset2=232 \
--AMITag=r14799 \
--steering doOverlay doRDO_TRIG doTRIGtoALL"

  echo ""
  echo "=== ${kind}/${label} (${MODE}, maxEvents=${MAX_EVENTS}) ============="
  echo "  build : ${bdir}"
  echo "  inDS  : ${hits_ds}"
  echo "  BKG   : ${RDO_BKG_DS}"
  echo "  outDS : ${outDS}"
  echo "======================================================================"

  prun \
    --useAthenaPackages \
    --inDS "${hits_ds}" \
    --secondaryDSs "${bkg_spec}" \
    --nFilesPerJob "${PAIRS_PER_JOB}" \
    --outDS "${outDS}" \
    --outputs "${outFile}" \
    --nCore "${NCORE}" \
    ${DRY_RUN:+--noSubmit} \
    --exec "${EXEC}"
}

# --- Main --------------------------------------------------------------------
run_all_samples() {
  if [ ! -f "${RESOLVED_JSON}" ]; then
    echo "submit_common.sh: ${RESOLVED_JSON} not found — run resolve_datasets.py first" >&2
    exit 1
  fi

  local src="${ATHENA_DIR}/athena"
  if [ -d "${src}" ]; then
    if [ -n "$(git -C "${src}" status --porcelain)" ]; then
      echo "submit_common.sh: ${src} has uncommitted changes — commit or stash them before submitting" >&2
      exit 1
    fi
    echo "submit_common.sh: checking out branch '${BRANCH}' in ${src}"
    git -C "${src}" checkout --quiet "${BRANCH}" \
      || { echo "submit_common.sh: 'git checkout ${BRANCH}' failed" >&2; exit 1; }
  fi

  ensure_grid_proxy

  local bdir setup
  case "${BRANCH}" in
    trigger_options)   bdir="${ATHENA_DIR}/trigger_options" ;;
    base_monitoring)   bdir="${ATHENA_DIR}/base_build" ;;
    pileup_monitoring) bdir="${ATHENA_DIR}/pileup_build" ;;
    *) echo "submit_common.sh: unknown BRANCH '${BRANCH}'" >&2; exit 1 ;;
  esac
  setup="${bdir}/${PLATFORM}/setup.sh"

  (
    set +e
    source "${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh"
    asetup "${RELEASE}" || { echo "asetup ${RELEASE} failed" >&2; exit 1; }
    source "${setup}"   || { echo "sourcing ${setup} failed" >&2; exit 1; }
    command -v prun >/dev/null 2>&1 || lsetup panda
    set -e

    python3 - "${RESOLVED_JSON}" "${KIND_FILTER}" "${SCRIPT_DIR}" <<'PYEOF'
import json, sys
resolved = json.load(open(sys.argv[1]))
kind_filter = sys.argv[2]
sys.path.insert(0, sys.argv[3])
from samples import ALL_SAMPLES
for s in ALL_SAMPLES:
    if kind_filter and s.kind != kind_filter:
        continue
    entry = resolved.get(s.daod_did, {})
    hits_ds = entry.get("hits_ds")
    if not hits_ds:
        print(f"SKIP\t{s.kind}\t{s.label}\t(unresolved in {sys.argv[1]})", file=sys.stderr)
        continue
    print(f"{s.kind}\t{s.label}\t{hits_ds}")
PYEOF
  ) > /tmp/crbdt_samples_${MODE}_${STAMP}.tsv

  while IFS=$'\t' read -r kind label hits_ds; do
    submit_sample "${kind}" "${label}" "${hits_ds}"
  done < /tmp/crbdt_samples_${MODE}_${STAMP}.tsv

  echo ""
  echo "Done. Monitor at https://bigpanda.cern.ch/user/  (or: pbook)"
  echo "Full output saved to ${LOG_FILE}"
}
