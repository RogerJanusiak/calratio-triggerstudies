# CalRatio HLT Emulation Project (Era2)

An emulation of the CalRatio HLT trigger written in Python. This allows for rapid development and testing of trigger changes without needing to build parts of Athena.

**Current Trigger:** `HLT_j30_momemfracXXX_calratio_L1jJ160`

---

## Table of Contents

1. [Getting Started](#getting-started)
   - [Python Environment Setup](#python-environment-setup)
   - [CondorWorkflows Setup](#condorworkflows-setup)
2. [Workflow/Data Eras](#workflowdata-eras)
3. [Repository Structure](#repository-structure)
   - [Emulation](#emulation)
   - [Simulation](#simulation)
   - [Emulation Studies](#emulation-studies)
   - [Data Studies](#data-studies)
   - [Design Studies](#design-studies)
   - [Test Data Studies](#test-data-studies)
4. [Trigger Data Workflow (Condor)](#trigger-data-workflow-condor)
   - [Step 1: Trigger Simulation](#step-1-trigger-simulation)
   - [Step 2: AOD Creation](#step-2-aod-creation)
5. [Branch Configuration](#branch-configuration)

---

## Getting Started

### Python Environment Setup

Run the setup script from the repo root to create a Python virtual environment and install all dependencies:

```bash
bash setup.sh
```

Once complete, activate the environment before running any notebooks or scripts:

```bash
source .venv/bin/activate
```

### CondorWorkflows Setup

Before submitting any Condor jobs, run the CondorWorkflows setup script to configure your GitLab OAuth token and data directory:

```bash
bash CondorWorkflows/setup.sh
```

This writes your configuration to `CondorWorkflows/config.sh` and creates the required Condor log directories. You only need to run this once (or again if your token or data directory changes).

Before submitting a job, load your config:

```bash
source CondorWorkflows/config.sh
condor_submit CondorWorkflows/Sim/TriggerSimulation.sub
```

---

## Workflow/Data Eras

Work is organized into Eras to keep different phases of research separate. Each Era corresponds to a branch in this repo.

| Era | Description |
|-----|-------------|
| Era 1 | Pre-Pileup Algo. Data was generated for each step of the trigger using the entire pipeline. Monitoring Tools were not fully used. Use this Era to get stage information of the pre-pileup algo with the full pipeline. |
| Era 2 (main branch) | Implementation of Monitoring Tools into the data pipeline for both the pre-pileup and pileup algos. |

> All information in this README is for **Era 2**. For Era 1 details, see that branch in this repo.

---

## Repository Structure

### Emulation

**File:** `emulation.ipynb`

This is the "production" version of the trigger — it matches the current trigger behavior exactly. Use this as a starting point when developing changes, but **do not** use it for testing updates. It should only be updated once a trigger change has been validated and promoted to production.

#### Emulation Dataset

Running the emulation requires a specific AOD file, which is stored on rucio. Alternatively, it can be generated using the [Trigger Data Workflow](#trigger-data-workflow-condor) described below.

> **Note:** The rucio dataset path will be added here.

---

### Simulation

Athena is used to simulate the trigger so that the emulation can be validated against it. The process is:

1. Start with an RDO file.
2. Run the trigger simulation on the RDO (outputs another RDO).
3. Convert the output RDO into an AOD.
4. Run FactoryTools on the AOD.
5. Run `simulation.ipynb` to view the trigger simulation results.

> **Note:** Detailed instructions for each step will be added here.

---

### Emulation Studies

This folder is for testing and developing potential changes to the HLT. **This is where active trigger development should happen.** Create new files here when testing modifications — do not use `emulation.ipynb` directly for this.

---

### Data Studies

Scripts and notebooks used to probe and understand the data being used, including the RDO, AOD, and DAOD formats.

---

### Design Studies

A workspace for verifying that specific pieces of emulation or simulation logic are working correctly before integrating them into the main emulation code.

---

### Test Data Studies

Files used to test scripts in this repo using hand-crafted fake data. The test data is designed to cover edge cases. If you suspect a bug in any script, this is a good place to start your investigation.

---

## Trigger Data Workflow (Condor)

This workflow tracks how data is processed for the CalRatio HLT trigger research using **HTCondor** on the UChicago Analysis Facility. The general approach can be adapted to other facilities.

### Step 1: Trigger Simulation

Starting from a `tmp.RDO` file, run the trigger simulation using the script in the `Sim/` folder. This produces a new RDO file.

The base tmp.RDO file can be downloaded from here:
`rucio download user.rjanusia:tmp.RDO`

### Step 2: AOD Creation

Convert the RDO output from Step 1 into an AOD using the script in the `AOD/` folder.

---

## Branch Configuration

When submitting jobs, you can specify which Athena branch to use. Each branch has a distinct purpose:

| Branch | Purpose |
|--------|---------|
| `base_changes` | Stores changes to the Menu. All other branches are based off this one. |
| `base_monitoring` | Provides base monitoring data from pileup and non-pileup algos. The pileup monitoring info has preselection applied. |
| `pileup_monitoring` | Monitoring information for the pileup algo with no preselection applied. |
| `aod_testing` | This branch passes all jets through the base chain in order to see what is going through it. |


The branch name also replaces the trigger chain components when passed into the job submission.
