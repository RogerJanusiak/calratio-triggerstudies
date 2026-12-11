# CalRatio HLT Emulation Project

An emulation of the CalRatio HLT trigger written in Python. This allows for rapid development and testing of trigger changes without needing to build parts of Athena.

**Current Trigger:** `HLT_j30_momemfracXXX_calratio_L1jJ160`

---

## Emulation

**File:** `emulation.ipynb`

This is the "production" version of the trigger — it matches the current trigger behavior exactly. Use this as a starting point when developing changes. For experimenation work to improve the emulation/trigger please create a new branch!

### Emulation Dataset

Running the emulation requires a specific AOD file, which is stored on rucio. Alternatively, it can be generated using the `data_processing` condor workflows found in the corresponding branch.

> **Current Rucio DS:** user.rjanusia:AOD_Trig_base_monitoring 

### Running Emulation

To run the emulation setup a .venv and install this package into it with `pip install -e .` (run from the repository root — this pulls in all dependencies and makes the `calratioemulation` package importable from the notebooks). You will also need to setup to use ServiceX. To learn how to use this you can use this [documentation](https://tryservicex.org/guide/setup.html)

---

## ML track emulation

Supply the externally trained XGBoost model with
`mltrack_emulation.apply_emulation(data, model_path="/path/to/model.json")`.
For the background study notebook, set `CALRATIO_TRACK_MODEL` to the model
file path before starting Jupyter. The model must accept the track features
`pt`, `phi`, `eta`, `d0`, `qOverP`, `delta_z0`, and `theta` in that order.

## Sub Folders and Tools

### Data Processing

Sometimes you might need to recreate the AOD file that the emulation uses. The main reason for this is that a chain that you need to emulate on is not current setup in the AOD. To do this navigate to the `data_processing` directory and follow the instructions in the README.md file located in that branch. 

---

## Current Branches

### track_cut_improvements

After completing some studies the best way for us to move forward is by reducing the number of pileup tracks that get used to veto jets. This branch is dedicated to the studies and tools for the development of this cuts improvements.

---

## Contribution Guide

To make improvements to the emulation code please create a branch and a MR when you are done. Version 1.0 is the first version of the emulation that matches the trigger at the top of the file. All changes from this may not match the current trigger being used.