#!/bin/bash
branch="$1"
trigger_chain="$2"

output_dir="/data/rjanusia/CalRatio/WorkingData/E2/${branch}/${trigger_chain}/Sim"
mkdir -p "$output_dir"

mkdir -p workingDir
cd workingDir

export ATLAS_LOCAL_ROOT_BASE=/cvmfs/atlas.cern.ch/repo/ATLASLocalRootBase
export ALRB_localConfigDir=$HOME/localConfig
source ${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh

cat << EOF > package_filters.txt
+ Trigger/TriggerCommon/TriggerMenuMT
+ Trigger/TrigHypothesis/TrigHLTJetHypo
- .*
EOF

mkdir build
mkdir run

git clone https://oauth2:REDACTED.01.100h8qinh@gitlab.cern.ch/rjanusia/athena.git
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

TRIGGER="${trigger_chain}" athena.py --preloadlib=$ATLASMKLLIBDIR_PRELOAD/libintlc.so.5:$ATLASMKLLIBDIR_PRELOAD/libimf.so --CA \
/home/rjanusia/WorkingDirectory/CalRatio/calratioemulation/CondorWorkflows/Sim/runargs.RDOtoRDOTrigger.py

cp tmp.RDO_TRIG /data/rjanusia/CalRatio/WorkingData/E2/${branch}/${trigger_chain}/Sim/tmp.RDO_TRIG_"$branch"
cp expert-monitoring.root /data/rjanusia/CalRatio/WorkingData/E2/${branch}/${trigger_chain}/Sim/expert-monitoring-"$branch".root
