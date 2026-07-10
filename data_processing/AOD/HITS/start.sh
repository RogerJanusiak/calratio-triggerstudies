#!/bin/bash
# Arguments are supplied per job by HITStoAOD.sub (see make_jobs.sh):
#   $1 = branch, $2 = input HITS file, $3 = input RDO_BKG file, $4 = tag
branch="$1"
INPUT_HITS="$2"
INPUT_RDO_BKG="$3"
tag="$4"

if [ -z "$branch" ] || [ -z "$INPUT_HITS" ] || [ -z "$INPUT_RDO_BKG" ] || [ -z "$tag" ]; then
  echo "start.sh: expected 'branch inputHITS inputRDO tag' arguments, got: $*" >&2
  exit 1
fi

# ---------------------------------------------------------------------------
# Knobs — edit these to change the number of events.
# ---------------------------------------------------------------------------
MAX_EVENTS="-1"          # -1 = all events; set to e.g. 10 for a quick test

CONDTAG='OFLCOND-MC23-SDR-RUN3-11-02'
GEOTAG='ATLAS-R3S-2021-03-02-00'

output_dir="${DATA_DIR}/${branch}/HITS"
mkdir -p "$output_dir"

mkdir -p workingDir
cd workingDir

export ATLAS_LOCAL_ROOT_BASE=/cvmfs/atlas.cern.ch/repo/ATLASLocalRootBase
export ALRB_localConfigDir=$HOME/localConfig
source ${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh

# ---------------------------------------------------------------------------
# Build the custom Athena for this branch (only the trigger packages), so the
# branch's trigger changes take effect in the trigger simulation step.
# ---------------------------------------------------------------------------
cat << EOF > package_filters.txt
+ Trigger/TriggerCommon/TriggerMenuMT
+ Trigger/TrigHypothesis/TrigHLTJetHypo
- .*
EOF

mkdir build
mkdir run

git clone https://oauth2:${GITLAB_TOKEN}@gitlab.cern.ch/rjanusia/athena.git
cd athena
git checkout $branch
asetup Athena,24.0.132

cd ../build
cmake -DATLAS_PACKAGE_FILTER_FILE=../package_filters.txt ../athena/Projects/WorkDir
make -j

cd ../run
source ../build/x86_64-el9-gcc13-opt/setup.sh

# Ensure local build takes precedence by prepending to Python path
export PYTHONPATH=../build/x86_64-el9-gcc13-opt/python:$PYTHONPATH

# ---------------------------------------------------------------------------
# CalRatio trigger chains to keep in the trigger sim + AOD. Keep this list in
# sync with Sim/runargs.RDOtoRDOTrigger.py and AOD/runargs.RAWtoALL.py.
# ---------------------------------------------------------------------------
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

# Applied to every substep. The overlay step ignores these trigger flags; the
# RDOtoRDOTrigger step uses the menu + selectChains, and the RAWtoALL step also
# uses AODEDMSet='AODFULL' to write the full trigger EDM into the AOD.
trigCfg="ConfigFlags.Trigger.triggerMenuSetup='Dev_pp_run3_v1';ConfigFlags.Trigger.AODEDMSet='AODFULL';ConfigFlags.Trigger.selectChains=[${triggerChains}];"

# ---------------------------------------------------------------------------
# Overlay -> trigger sim -> reconstruction, in a single transform.
# ---------------------------------------------------------------------------
ATHENA_CORE_NUMBER=12 \
Reco_tf.py \
      --CA 'default:True' \
      --inputHITSFile "${INPUT_HITS}" \
      --inputRDO_BKGFile "${INPUT_RDO_BKG}" \
      --outputAODFile 'myAOD.pool.root' \
      --perfmon 'fullmonmt' \
      --maxEvents "${MAX_EVENTS}" \
      --multithreaded='True' \
      --preInclude 'all:Campaigns.MC23c' \
      --preExec "all:${trigCfg}" \
      --postInclude 'default:PyJobTransforms.UseFrontier' \
      --skipEvents '0' \
      --autoConfiguration 'everything' \
      --conditionsTag ${CONDTAG} \
      --geometryVersion ${GEOTAG} \
      --runNumber '601237' \
      --digiSeedOffset1 '232' \
      --digiSeedOffset2 '232' \
      --AMITag 'r14799' \
      --steering 'doOverlay' 'doRDO_TRIG' 'doTRIGtoALL'

# ---------------------------------------------------------------------------
# Copy outputs to the data directory.
# ---------------------------------------------------------------------------
cp myAOD.pool.root "${output_dir}/AOD_Trig_${branch}_${tag}.pool.root.1"
[ -f expert-monitoring.root ] && cp expert-monitoring.root "${output_dir}/expert-monitoring-${branch}_${tag}.root"
