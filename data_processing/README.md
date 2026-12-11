# Data Processing

Use [ht_condor/](ht_condor/README.md) for local batch processing or [grid/](grid/) for grid AOD production.

## AOD

Everything required to go from an RDO to an AOD with the correct CalRatio triggers inside of it. The processing runs as HTCondor jobs in two steps:

1. **Sim** — runs the trigger simulation (`RDOtoRDOTrigger`) using a custom build of Athena (https://gitlab.cern.ch/rjanusia/athena), producing an `RDO_TRIG` file and trigger monitoring histograms.
2. **AOD** — reconstructs the `RDO_TRIG` into an AOD (`RAWtoALL`) with the full trigger EDM.

Each step runs once per Athena branch, where each branch contains a different set of trigger changes being studied. These are the configurations that were used to generate the dataset `user.rjanusia:CalRatio_Emulation_AOD_v2`.

See [ht_condor/README.md](ht_condor/README.md) for the full file-by-file breakdown, setup instructions (`setup.sh` / `config.sh`), and how to submit the Condor jobs.
