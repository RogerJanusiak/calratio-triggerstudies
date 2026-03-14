#!/bin/bash
branch="$1"
trigger_chain="$2"

output_dir="/data/rjanusia/CalRatio/WorkingData/E2/${branch}/${trigger_chain}/FT"
mkdir -p "$output_dir"

mkdir -p workingDir
cd workingDir

mkdir src build run;
cd src;

git clone --recursive https://oauth2:REDACTED@gitlab.cern.ch/tovsiann/FactoryTools.git

cd FactoryTools/
git checkout trigger_emulation_condor
git submodule update
source FactoryTools/util/dependencyHacks.sh
cp FactoryTools/util/CMakeLists.txt.TopLevel ../CMakeLists.txt
source FactoryTools/util/setup.sh

cd ../../
cd build
cmake ../src/
make

source x86_64-el9-gcc13-opt/setup.sh
chmod a+x x86_64-el9-gcc13-opt/bin/run_trigger.py

cd ../run/
source ../build/x86_64-el9-gcc13-opt/setup.sh
run_trigger.py --regionName trigger --nevents -1 --verbosity info --inputDS /data/rjanusia/CalRatio/WorkingData/E2/${branch}/${trigger_chain}/AOD/AOD_Trig_"$branch".pool.root.1 --triggerChain ${trigger_chain}

cp -r submit_dir $output_dir/submit_dir