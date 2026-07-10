#!/usr/bin/env athena.py --CA
# Run arguments file auto-generated on Wed Mar 27 03:12:43 2024 by:
# JobTransform: RDOtoRDOTrigger
# Version: $Id: trfExe.py 792052 2017-01-13 13:36:51Z mavogel $
# Import runArgs class

triggerChains = (
    "'HLT_j0_L1jJ160'," +
    "'HLT_j30_momemfrac006_calratio_L1jJ160'," +
    "'HLT_j30_momemfrac008_calratio_L1jJ160'," +
    "'HLT_j30_momemfrac024_calratio_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac006_calratio_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac008_calratio_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac024_calratio_L1jJ160'," +
    "'HLT_j30_momemfrac006_calratio_notrack_L1jJ160'," +
    "'HLT_j30_momemfrac008_calratio_notrack_L1jJ160'," +
    "'HLT_j30_momemfrac024_calratio_notrack_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac006_calratio_notrack_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac008_calratio_notrack_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac024_calratio_notrack_L1jJ160'," +
    "'HLT_j30_momemfrac008_calratiovar_roiftf_preselj20emf8_L1jJ160'," +
    "'HLT_j30_momemfrac008_calratiovar_notrack_roiftf_preselj20emf8_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac008_calratiovar_roiftf_preselj20emf8_L1jJ160'," +
    "'HLT_j30_momemfrac006_L1jJ160'," +
    "'HLT_j30_momemfrac008_L1jJ160'," +
    "'HLT_j30_CLEANllp_momemfrac006_L1jJ160'"
)

from PyJobTransforms.trfJobOptions import RunArguments
runArgs = RunArguments()
runArgs.trfSubstepName = 'RDOtoRDOTrigger' 

runArgs.perfmon = 'fastmonmt'
runArgs.postInclude = ['PyJobTransforms.UseFrontier']
runArgs.preExec = [
    "from AthenaCommon.Logging import log; "
    "log.setLevel(3);",
    "ConfigFlags.Trigger.selectChains=[" + triggerChains + "];",
    "ConfigFlags.Trigger.triggerMenuSetup='Dev_pp_run3_v1';"
]
runArgs.preInclude = ['Campaigns.MC23c']
runArgs.autoConfiguration = ['everything']
runArgs.conditionsTag = 'OFLCOND-MC23-SDR-RUN3-11-02'
runArgs.geometryVersion = 'ATLAS-R3S-2021-03-02-00'
runArgs.runNumber = 537565
runArgs.digiSeedOffset1 = 1
runArgs.digiSeedOffset2 = 1
runArgs.AMITag = 'r15311'
runArgs.jobNumber = 1

runArgs.athenaopts = ['--preloadlib=$ATLASMKLLIBDIR_PRELOAD/libintlc.so.5:$ATLASMKLLIBDIR_PRELOAD/libimf.so']

# Explicitly added to process all events in this step
runArgs.maxEvents = -1

 # Input data
runArgs.inputRDOFile = ['/data/rjanusia/CalRatio/tmp.RDO']
runArgs.inputRDOFileType = 'RDO'
runArgs.inputRDOFileNentries = 20000
runArgs.RDOFileIO = 'temporary'

 # Output data
runArgs.outputRDO_TRIGFile = 'tmp.RDO_TRIG'
runArgs.outputRDO_TRIGFileType = 'RDO'

 # Extra runargs

 # Extra runtime runargs

 # Literal runargs snippets

 # Executor flags
runArgs.totalExecutorSteps = 0

 # Threading flags
runArgs.nprocs = 0
runArgs.threads = 8
runArgs.concurrentEvents = 8

 # Import skeleton and execute it
from RecJobTransforms.RDOtoRDO_TRIG_Skeleton import fromRunArgs
fromRunArgs(runArgs)
