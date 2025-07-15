#!/bin/bash
trigger_parts="$1"
trigger_chain="$2"

output_dir="/data/rjanusia/CalRatio/${trigger_parts}/${trigger_chain}/AOD"
mkdir -p "$output_dir"

mkdir -p workingDir
cd workingDir

export ATLAS_LOCAL_ROOT_BASE=/cvmfs/atlas.cern.ch/repo/ATLASLocalRootBase
export ALRB_localConfigDir=$HOME/localConfig
source ${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh

asetup Athena,24.0,latest

TRIGGER="${trigger_chain}" athena.py --preloadlib=$ATLASMKLLIBDIR_PRELOAD/libintlc.so.5:$ATLASMKLLIBDIR_PRELOAD/libimf.so --CA \
--filesInput=/data/rjanusia/CalRatio/${trigger_parts}/${trigger_chain}/Sim/tmp.RDO_TRIG_"$trigger_parts" \
/home/rjanusia/WorkingDirectory/CalRatio/CondorWorkflow/AOD/runargs.RAWtoALL.py

cp AOD_Trig.pool.root.1 /data/rjanusia/CalRatio/${trigger_parts}/${trigger_chain}/AOD/AOD_Trig_"$trigger_parts".pool.root.1