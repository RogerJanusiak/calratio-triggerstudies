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




