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

Run 3 and Run 4 share the jet and track cuts in [base_emulation.py](base_emulation.py). [queries.py](queries.py) selects trigger-matched jets for Run 3 and reads the event-level L1 seed and uncalibrated jets for Run 4. For the [ML track emulation](emulations/mltrack_emulation.py), set `CALRATIO_TRACK_MODEL` to the externally trained XGBoost model file before running the notebook. The model expects `pt`, `phi`, `eta`, `d0`, `qOverP`, `delta_z0`, and `theta` in that order.

The reference monitoring AOD is available on Rucio as `user.rjanusia:AOD_Trig_base_monitoring`. Grid and HTCondor production workflows live in the companion repository `calratio-triggerflows`.

## Run 4 CalRatio efficiency

Open [the Run 4 efficiency notebook](studies/run4/run4_calratio_efficiency.ipynb) in a Jupyter kernel with ServiceX configured. It estimates CalRatio efficiency in the PU200 validation AOD for signal DSID `537850` using the recorded L1 seed, HLT jets, and full-scan FTF tracks. It plots the full selection efficiency and the efficiency conditional on L1.

## Track isolation studies

The `track_iso` branch contains the earlier track-veto, pileup-significance, and track-training studies together with their contemporary emulation notebook and utilities.

## GitHub Actions and study websites

CI checks Python syntax on branch pushes and pull requests. When a study branch contains
`website/build.py`, CI also builds the site with Python 3.11. A push to that branch
publishes `website/public/` under its branch slug, for example `track_iso` becomes
`track-iso/`. Choose branch names with distinct slugs. Pull requests only validate the
build, and the default branch has no website.

To enable publishing, add a write-enabled repository deploy key and save its private
key as the Actions secret `PAGES_DEPLOY_KEY`. After the first site build creates the
`gh-pages` branch, select **Settings → Pages → Deploy from a branch → gh-pages → / (root)**.
