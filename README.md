# CalRatio trigger studies

This repository contains Python emulations of the CalRatio HLT trigger and the notebooks that use them. The reference trigger is `HLT_j30_momemfracXXX_calratio_L1jJ160`.

## Run the background study

From the repository root, create a Python 3.10+ virtual environment and install the study code.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Configure [ServiceX access](https://tryservicex.org/guide/setup.html), then open [the background study](studies/background_study.ipynb) in Jupyter using this environment as the kernel. The import name is `calratioemulation` to keep existing notebooks compatible.

The [base emulation](emulations/base_emulation.py) implements the reference trigger. For the [ML track emulation](emulations/mltrack_emulation.py), set `CALRATIO_TRACK_MODEL` to the externally trained XGBoost model file before running the notebook. The model expects `pt`, `phi`, `eta`, `d0`, `qOverP`, `delta_z0`, and `theta` in that order.

The reference monitoring AOD is available on Rucio as `user.rjanusia:AOD_Trig_base_monitoring`. Grid and HTCondor production workflows live in the companion repository `calratio-triggerflows`.

## Track isolation studies

The `track_iso` branch contains the earlier track-veto, pileup-significance, and track-training studies together with their contemporary emulation notebook and utilities.
