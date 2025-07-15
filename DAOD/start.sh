#!/bin/bash

tag="$1"

output_dir="/data/rjanusia/CalRatio/Derivations/$tag"
mkdir -p "$output_dir"

mkdir -p workingDir
cd workingDir

export ATLAS_LOCAL_ROOT_BASE=/cvmfs/atlas.cern.ch/repo/ATLASLocalRootBase
export ALRB_localConfigDir=$HOME/localConfig
source ${ATLAS_LOCAL_ROOT_BASE}/user/atlasLocalSetup.sh

lsetup asetup
lsetup git

mkdir build
mkdir run

git atlas init-workdir https://oauth2:REDACTED@gitlab.cern.ch/rjanusia/athena.git -p DerivationFramework/DerivationFrameworkLLP

cd athena
git checkout derivation_default

cd ../build
asetup Athena,25.0.31

cmake ../athena/Projects/WorkDir
make

cd ../run
source ../build/x86_64-el9-gcc13-opt/setup.sh

Derivation_tf.py --CA --inputAODFile /data/rjanusia/CalRatio/L1_GeV_CalRatio_Track/HLT_j30_L1jJ160/AOD/AOD_Trig_L1_GeV_CalRatio_Track.pool.root.1 --outputDAODFile outputLLP1.root --formats LLP1 --maxEvents 100

cp DAOD_LLP1.outputLLP1.root "$output_dir/outputLLP1_$tag.root"
cp log.Derivation "$output_dir/log.Derivation_$tag"