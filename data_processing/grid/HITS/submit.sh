#!/bin/bash
# ---------------------------------------------------------------------------
# submit.sh — Submit the CalRatio HITS->AOD (overlay + trigger sim + reco)
# workflow to the grid with `prun`, one submission per custom Athena build.
#
# On HTCondor each job rebuilt Athena and ran one Reco_tf.py over a locally
# paired (HITS, RDO_BKG) file. On the grid you instead:
#   * build once locally (already done — see the *_build dirs in ../../../Athena
#     or grid/build.sh), and let `prun --useAthenaPackages` ship the compiled
#     work area with the job, and
#   * let the grid fan the transform out over every file in the input dataset,
#     with the pileup background supplied as a paired secondary dataset.
#
# prun ships exactly one work area per submission, so each build (which contains
# a different branch's compiled trigger code) is its own grid job:
#
#   label               build dir (in ../../../Athena)
#   ------------------  --------------------------------
#   base_monitoring     base_build
#   pileup_monitoring   pileup_build   (dir name is missing an "o")
#
# The script sets up everything itself — ATLAS tools (prun via panda, rucio),
# and a grid proxy. You only run this one script; the sole manual step is
# typing your grid certificate passphrase if there is no valid proxy yet.
#
# Prerequisites:
#   # the *_build dirs must already be compiled (see grid/build.sh)
#
# Usage:
#   ./submit.sh                        # submit both builds
#   ./submit.sh base_monitoring        # submit just one
#   DRY_RUN=1 ./submit.sh              # build the sandbox + print prun, don't submit
#
# Common overrides (env):
#   NICKNAME=rjanusia   MAX_EVENTS=-1   NCORE=8   NFILES=1
#   ATHENA_DIR=/path/to/Athena
# ---------------------------------------------------------------------------
set -eo pipefail

# --- Grid inputs -----------------------------------------------------------
HITS_DS="mc23_13p6TeV:mc23_13p6TeV.801169.Py8EG_A14NNPDF23LO_jj_JZ4.merge.HITS.e8514_e8528_s4159_s4114_tid34124976_00"
RDO_BKG_DS="mc23_13p6TeV:mc23_13p6TeV.900149.PG_single_nu_Pt50.merge.RDO.e8514_e8528_s4153_d1879_d1880_tid33837523_00"

# --- Knobs -----------------------------------------------------------------
RELEASE="Athena,24.0.132"
PLATFORM="x86_64-el9-gcc13-opt"
NICKNAME="${NICKNAME:-$(whoami)}"
MAX_EVENTS="${MAX_EVENTS:--1}"     # -1 = all events in the job's input file(s)
NCORE="${NCORE:-8}"                # request a multicore slot; runs AthenaMT
NFILES="${NFILES:-1}"              # only process the first NFILES of the inDS
                                   # (1 = single-file test; set NFILES=0 for all)
PAIRS_PER_JOB="${PAIRS_PER_JOB:-1}"  # HITS files per job, matched 1:1 to the SAME
                                     # number of RDO_BKG files. Overlay processes
                                     # min(signal,bkg) events, so these MUST be equal
                                     # or the HITS->RDO event-count check fails
                                     # (TRF_EXEC_VALIDATION_EVENTCOUNT). Each file is
                                     # ~10000 events / ~2.8 h, so keep this modest.
# Pair each HITS file with its own RDO_BKG file (1 HITS : 1 distinct RDO),
# drawing from the full RDO dataset rather than recycling a small subset.
# RDO_MATCH restricts the BKG stream to a filename regex (4th --secondaryDSs
# field); leave it empty to use every file. NOTE: the full dataset previously
# tripped JEDI's 6 TB transfer throttle (see task 51435546) — if that recurs,
# set RDO_MATCH='.*\._(0000[0-9][0-9]|000100)\..*' to fall back to reusing a
# ~100-file subset (also re-add --reusableSecondary BKG to the prun call).
RDO_MATCH="${RDO_MATCH:-}"
STAMP="$(date +%Y%m%d_%H%M%S)"     # shared across both builds so they group

# Same trigger tags/conditions as the Condor job (HITS/start.sh).
CONDTAG='OFLCOND-MC23-SDR-RUN3-11-02'
GEOTAG='ATLAS-R3S-2021-03-02-00'

# --- Paths -----------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ATHENA_DIR="${ATHENA_DIR:-$(cd "${SCRIPT_DIR}/../../../Athena" && pwd)}"

# Mirror everything (stdout + stderr) to a timestamped log so the output is
# never lost if the terminal window closes on exit. The path is echoed here
# and again at the end so you can always find it.
LOG_FILE="${SCRIPT_DIR}/submit_${STAMP}.log"
exec > >(tee -a "${LOG_FILE}") 2>&1
echo "submit.sh: logging all output to ${LOG_FILE}"

export ATLAS_LOCAL_ROOT_BASE=/cvmfs/atlas.cern.ch/repo/ATLASLocalRootBase
export ALRB_localConfigDir="${HOME}/localConfig"

# Map a human-friendly branch label to its compiled build directory. The
# pileup dir name is intentionally spelled "monitring" to match what's on disk.
build_dir_for() {
  case "$1" in
    base_monitoring)   echo "${ATHENA_DIR}/base_build" ;;
    pileup_monitoring) echo "${ATHENA_DIR}/pileup_build" ;;
    *) return 1 ;;
  esac
}

# --- Trigger config (identical chain list to HITS/start.sh) ----------------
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

# The transform command prun runs on each worker. prun replaces %IN with the
# per-job HITS file and %BKG with the paired RDO_BKG file (see --secondaryDSs).
EXEC="Reco_tf.py \
--CA 'default:True' \
--inputHITSFile=%IN \
--inputRDO_BKGFile=%BKG \
--outputAODFile=myAOD.pool.root \
--maxEvents=${MAX_EVENTS} \
--multithreaded=True \
--preInclude 'all:Campaigns.MC23c' \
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

# --- Grid proxy ------------------------------------------------------------
# Make sure a valid grid proxy exists at $HOME/x509proxy so prun can submit,
# creating one if needed. Runs rucio's tools in a subshell so their Python
# environment can't leak into the Athena build env used for submission.
# X509_USER_PROXY is exported (in the parent shell) so prun picks up the proxy.
ensure_grid_proxy() {
  export X509_USER_PROXY="${HOME}/x509proxy"
  (
    # ATLAS setup scripts are not `set -e` clean.
    set +e
    source "${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh"
    lsetup rucio    # provides voms-proxy-init / voms-proxy-info
    if voms-proxy-info -exists -valid 1:00 -file "${X509_USER_PROXY}" >/dev/null 2>&1; then
      echo "submit.sh: reusing valid grid proxy at ${X509_USER_PROXY}"
    else
      echo "submit.sh: no valid grid proxy — creating one (enter your grid passphrase)"
      voms-proxy-init -voms atlas -valid 96:00 -out "${X509_USER_PROXY}" \
        || { echo "submit.sh: voms-proxy-init failed" >&2; exit 1; }
    fi
  ) || exit 1
}

# --- Submit one build ------------------------------------------------------
submit_one() {
  local label="$1"
  local bdir setup
  bdir="$(build_dir_for "${label}")" || { echo "submit.sh: unknown build '${label}'" >&2; return 1; }
  setup="${bdir}/${PLATFORM}/setup.sh"
  if [ ! -f "${setup}" ]; then
    echo "submit.sh: '${setup}' not found — is ${label} compiled?" >&2
    return 1
  fi

  # Ship the Python that matches THIS build's compiled C++.
  # `prun --useAthenaPackages` tars the InstallArea Python, and those files are
  # symlinks into the single shared athena/ source tree — so whatever branch is
  # checked out there is the Python that gets shipped, no matter which build
  # dir's compiled libraries we point prun at. Check out this build's branch
  # (label == branch name) first, otherwise one branch's Python ships against
  # another branch's algorithms and the job dies at trigger-config time, e.g.
  #   AttributeError: 'TrigJetCRHypoAlg' object has no attribute 'MonTool'
  local src="${ATHENA_DIR}/athena"
  if [ -n "$(git -C "${src}" status --porcelain)" ]; then
    echo "submit.sh: ${src} has uncommitted changes — commit or stash them before submitting" >&2
    return 1
  fi
  echo "submit.sh: checking out branch '${label}' in ${src} so shipped Python matches ${bdir}"
  git -C "${src}" checkout --quiet "${label}" \
    || { echo "submit.sh: 'git checkout ${label}' failed — does a branch named '${label}' exist?" >&2; return 1; }

  # Isolate each build's environment so one submission can't leak into the next.
  (
    # ATLAS setup scripts are not `set -e` clean.
    set +e
    source "${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh"
    asetup "${RELEASE}" || { echo "asetup ${RELEASE} failed" >&2; exit 1; }
    source "${setup}"   || { echo "sourcing ${setup} failed" >&2; exit 1; }  # sets WorkDir_DIR
    command -v prun >/dev/null 2>&1 || lsetup panda
    set -e

    if ! command -v prun >/dev/null 2>&1; then
      echo "submit.sh: prun not found — run 'lsetup panda' first" >&2
      exit 1
    fi

    local outDS="user.${NICKNAME}.calratio.${label}.HITStoAOD.${STAMP}/"

    # Limit the number of input files (NFILES=0 -> process the whole dataset).
    local nfiles_arg=""
    if [ "${NFILES}" -gt 0 ] 2>/dev/null; then
      nfiles_arg="--nFiles ${NFILES}"
    fi

    # Restrict the BKG stream to the RDO_MATCH subset (4th field of
    # --secondaryDSs is a filename-matching regex). Built conditionally so
    # RDO_MATCH="" falls back to the plain 3-field form.
    local bkg_spec="BKG:${PAIRS_PER_JOB}:${RDO_BKG_DS#*:}"
    if [ -n "${RDO_MATCH}" ]; then
      bkg_spec="${bkg_spec}:${RDO_MATCH}"
    fi

    echo ""
    echo "=== ${label} ==============================================="
    echo "  build : ${bdir}"
    echo "  inDS  : ${HITS_DS}"
    echo "  BKG   : ${RDO_BKG_DS}"
    echo "  match : ${RDO_MATCH:-<all files>}"
    echo "  outDS : ${outDS}"
    echo "==========================================================="

    # One task, one output dataset (--outDS): every job writes its own
    # myAOD.pool.root and JEDI collects them all as files inside that single
    # dataset. JEDI fans the task out into parallel jobs, each processing
    # PAIRS_PER_JOB HITS files matched 1:1 to PAIRS_PER_JOB RDO_BKG files:
    #   --nFilesPerJob N        -> N HITS files  (N*10000 signal events) per job
    #   --secondaryDSs BKG:N:.. -> N RDO_BKG files (N*10000 bkg events) per job
    # Both counts come from PAIRS_PER_JOB so they can never drift apart.
    # Secondaries are NOT reusable, so each job consumes a distinct RDO_BKG
    # file — one HITS file paired with one RDO file, across the full inDS.
    prun \
      --useAthenaPackages \
      --inDS "${HITS_DS}" \
      --secondaryDSs "${bkg_spec}" \
      --nFilesPerJob "${PAIRS_PER_JOB}" \
      --outDS "${outDS}" \
      --outputs "myAOD.pool.root" \
      --nCore "${NCORE}" \
      ${nfiles_arg} \
      ${DRY_RUN:+--noSubmit} \
      --exec "${EXEC}"
  )
}

# --- Main ------------------------------------------------------------------
if [ "$#" -eq 0 ]; then
  set -- base_monitoring pileup_monitoring
fi

ensure_grid_proxy

for label in "$@"; do
  submit_one "${label}"
done

echo ""
echo "Done. Monitor at https://bigpanda.cern.ch/user/  (or: pbook)"
echo "Full output saved to ${LOG_FILE}"