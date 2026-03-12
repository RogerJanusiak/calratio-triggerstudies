# Trigger Data Workflow (for) Condor

This repo is setup in order to track changes to my workflow on how I process the data used for the CalRatio HLT trigger research. Specifically this is done using HTCondor on the UChicago Analysis Facility. The ideas of the code can be moved to another with some work.

## Workflow/Data Eras

In order to keep different parts of my work separate I am defining 'Eras' to the work. This will allow for me to create branches in this repo that will store the code for me to run things and produce data in a way that I may no longer need.

Here are the Eras:

- Era 1: Pre-Pileup Algo. Data was generated for each step up the trigger using the entire pipeline. Monitoring Tools were not used fully. Use this Era to get stage information of prepileup algo with the full pipeline.
- Era 2: The implementation of Monitoring Tools into the data pipeline for prepileup algo and pileup algo.

## Workflow Process

### Step 1: Trigger Simulation

Starting with the tmp.RDO file you run the Trigger simulation using the script in the Sim folder. This returns another RDO file. 

### Step 2: AOD Creation

Once you have run the RDO from the simulation you need to generate an AOD using it. This can be done using the script in the AOD folder.

### Step 3a: NTupling

If you want to run analysies on the AOD file you can get a ntuple from it using Factory Tools. This can be done using the script in the FT folder.

### Step 3b: Derivation

In order to run the emulation we need to use the derivation. Using the script in the DAOD folder you can get that script to run. If you are looking to run the derivation without any changes made to it, use the branch derivation_default. I will add a branch shortly that has none of the thinning and that will be derivation_no_thin.

## Trigger Configuration Format (Era 1)

In order to make job submission easier I created a way for you to run over different triggers. There are two variables that are being used in order to do this:

First: My step tracking annotation. 

Second: The trigger chain itself.

Example:

L1_GeV_CalRatio_Track HLT_j30_CLEANllp_momemfrac006_calratio_L1jJ160 

The tracking notation is used in the file systems and also used when picking branches in the athena repo. This is important because the trigger code changes between the various branches in order to have simulate different elements of the trigger. Right now there are two different branches that are important.

L1_GeV_CalRatio_Track - This runs the full trigger
L1_GeV_CalRatio - This skips the track matching step

There are other branches for the removal of CalRatio and GeV, but they don't do anything when running the simulation because the trigger is not run without that in the chain. This means the two options boil down to, run L1_GeV_CalRatio_Track if you are doing anything except the CalRatio without Tracks step. This is shown in the files.

The second variable is the trigger chain being run. The chain must be in the menu. That needs to be added to the branch that is being called.

## Branch Configuration Format (Era 2)

To allow for job submission to be easier you are able to pass through what branch of Athena you want to use. Each branch has a different purpose:

1. base_changes: This branch stores the changes to the Menu. All other branches are based off this one.
2. base_monitoring: This branch allows for the monitoring data from pileup and nonpileup algos. This gives just the base data. The pileup monitoring info has preselection added to it.
3. pileup_monitoring: This branch will have monitoring information for the pileup algo with no preselection done.

You will also need to feed the trigger chain into this similar to above. The branch name replaces the trigger parts.