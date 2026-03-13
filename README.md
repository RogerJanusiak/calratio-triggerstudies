## CalRatio HLT Emulation Project
As a step to improve the signal efficiency of the CalRatio HLT an emulation of it is being created using python. This should allow for us to make and test changes to the trigger quickly without having to build parts of Athena.

### Emulation

Emulation.ipynb does not currently emulate the HLT correctly. This is where the current work is being conducted.

Goal for emulation.ipynb:

emulation.ipynb is the "production" version of the trigger, meaning that this version of the emulation matches what the current behavior is. When testing updates and improvements to the trigger this is not the file that should be used. This is the starting point for making changes based on the current production trigger. This file should be updated once the trigger has been updated.

#### Emulation Input

In order to run the emulation you will need a LLP1 DAOD file. The derivation needs to be run using this command:

` Derivation_tf.py --CA --inputAODFile /eos/user/* --outputDAODFile outputLLP1.root --formats LLP1 `

It is important that the LLP1.py file does not add extra cuts on the tracks otherwise it will limit the tracks. Here is that file: [LLP1.py File](https://gitlab.cern.ch/pereirap/athena/-/blob/25.0-LLPCalRatio-2025-04-14/PhysicsAnalysis/DerivationFramework/DerivationFrameworkLLP/python/LLP1.py)

### Simulation

In order to test the emulation against the current trigger behavior we use athena to simulate the trigger and then get the data to an AOD to run a script on. For the simulation we start with and RDO and then run the trigger simulation on this. Then we Turn the output RDO into and AOD. After that we run FactoryTools on it and we are ready to run the simulation.ipynb script to see the results of the trigger simulation.

More detail on how to run the steps of this process will be added to this ReadMe soon.

### Data Studies

This folder and files are used to probe and understand the data that we are using. This includes the RDO, AOD and DOAD. 

### Design Studies

Sometimes there are parts of the emulation/simulation that I need to make sure that the code is working correctly before I put it into the emulation. This folder is a place for me to store these studies.

### Test Data Studies

The folder and files are used in order to test the scripts that are created in this repo. These files have fake hand created data that test the edge cases of what the scripts are trying to accomplish. If you belive that there is an error in any script checking these files is a good way to start an investigation into these errors.

### Emulation Studies

This folder and files are used to test potential changes to the HLT. This is where you should work when trying to make updates and changes to the trigger. Do not use the emulation.ipynb file for that, create a file in this folder to test changes made to the trigger.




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
