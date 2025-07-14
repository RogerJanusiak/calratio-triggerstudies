#!/bin/bash
trigger_parts="$1"
trigger_chain="$2"

output_dir="/data/rjanusia/CalRatio/${trigger_parts}/${trigger_chain}/Sim"
mkdir -p "$output_dir"

mkdir -p workingDir
cd workingDir

export ATLAS_LOCAL_ROOT_BASE=/cvmfs/atlas.cern.ch/repo/ATLASLocalRootBase
export ALRB_localConfigDir=$HOME/localConfig
source ${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh

rm -rf build/

cat << EOF > package_filters.txt
+ Trigger/TriggerCommon/TriggerMenuMT
+ Trigger/TrigHypothesis/TrigHLTJetHypo
- .*
EOF

mkdir build
mkdir run

git clone https://gitlab.cern.ch/rjanusia/athena.git
cd athena-trigger
git checkout trigger_additions_"$trigger_parts"
asetup Athena,24.0,latest

cd ../build
cmake -DATLAS_PACKAGE_FILTER_FILE=../package_filters.txt ../athena/Projects/WorkDir
make -j

cd ../run
source ../build/x86_64-el9-gcc13-opt/setup.sh

TRIGGER="${trigger_chain}" athena.py --preloadlib=$ATLASMKLLIBDIR_PRELOAD/libintlc.so.5:$ATLASMKLLIBDIR_PRELOAD/libimf.so --CA \
/home/rjanusia/WorkingDirectory/CalRatio/Simulation/Sim/runargs.RDOtoRDOTrigger.py

cp tmp.RDO_TRIG /data/rjanusia/CalRatio/${trigger_parts}/${trigger_chain}/Sim/tmp.RDO_TRIG_"$trigger_parts"
