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

Setup a .venv using the requirements.txt and run the emulation!

---

## Repo Branches

Work is organized into Eras to keep different phases of research separate. Each Era corresponds to a branch in this repo.

| Era | Description |
|-----|-------------|
| Era 1 | Pre-Pileup Algo. Data was generated for each step of the trigger using the entire pipeline. Monitoring Tools were not fully used. Use this Era to get stage information of the pre-pileup algo with the full pipeline. |
| Era 2 | Implementation of Monitoring Tools into the data pipeline for both the pre-pileup and pileup algos. |

> All information in this README is for **Era 2**. For Era 1/2 details, see that branch in this repo.

---

## Repository Structure

### Emulation

**File:** `emulation.ipynb`

This is the "production" version of the trigger — it matches the current trigger behavior exactly. Use this as a starting point when developing changes, but **do not** use it for testing updates. It should only be updated once a trigger change has been validated and promoted to production.

#### Emulation Dataset

Running the emulation requires a specific AOD file, which is stored on rucio. Alternatively, it can be generated using the [Trigger Data Workflow](#trigger-data-workflow-condor) described below.

> **Note:** The rucio dataset path will be added here.

---