# Data Processing

This folder contains all of the tools and configurations for the data processing that is required by trigger development. There are two independent pieces:

```
data_processing/
├── AOD/               # Condor workflows: RDO → RDO_TRIG → AOD with the CalRatio triggers
└── track_training/    # pip-installable CLI: AOD/DAOD → .parquet track training data
```

## AOD

Everything required to go from an RDO to an AOD with the correct CalRatio triggers inside of it. The processing runs as HTCondor jobs in two steps:

1. **Sim** — runs the trigger simulation (`RDOtoRDOTrigger`) using a custom build of Athena (https://gitlab.cern.ch/rjanusia/athena), producing an `RDO_TRIG` file and trigger monitoring histograms.
2. **AOD** — reconstructs the `RDO_TRIG` into an AOD (`RAWtoALL`) with the full trigger EDM.

Each step runs once per Athena branch, where each branch contains a different set of trigger changes being studied. These are the configurations that were used to generate the dataset `user.rjanusia:CalRatio_Emulation_AOD_v2`.

See [AOD/README.md](AOD/README.md) for the full file-by-file breakdown, setup instructions (`setup.sh` / `config.sh`), and how to submit the Condor jobs.

## Track Training

A pip-installable Python package providing a `fetch` command-line tool. Given a Rucio dataset identifier for an AOD/DAOD, it uses [ServiceX](https://servicex.readthedocs.io/) to skim the Inner Detector track information (pt, eta, phi, d0, z0, etc.), adds pileup-labeling columns, and writes the flattened per-track data to compressed `.parquet` files ready for training the trigger track-cut model.

See [track_training/README.md](track_training/README.md) for installation, usage, and all command-line options.
