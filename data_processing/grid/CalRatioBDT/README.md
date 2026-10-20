# CalRatio BDT AOD Replication

Regenerates AODs (HLT jets + FS tracks, same as the pileup-study workflow in
`../HITS/`) from the HITS files behind every signal + background DAOD the
`calratiobdt` training currently uses (`../../../../calratiobdt/core/samples.yaml`),
so the BDT can be retrained/evaluated on our own custom-trigger reconstruction
instead of the official derivation.

This submits ordinary grid tasks under your own Rucio scope via `prun` — the
same mechanism `../HITS/submit.sh` already uses for the pileup study. It is
**not** a formal/central production request, so there's no production-team
involvement and no separate approval step; the only thing to watch is your
own grid storage quota (see "Storage" below).

## Files

- `samples.py` — the signal (13 points) + background (JZ0–JZ8) sample list,
  restricted to the **mc23a campaign (`s4159`)** because that's the only
  campaign where the JZ background DAODs exist (see the docstring for the
  two signal points this excludes).
- `resolve_datasets.py` — walks each sample's DAOD through AMI to find its
  parent HITS dataset, writing `resolved_datasets.json`.
- `submit_common.sh` — shared submission logic (grid proxy, trigger chain
  list, per-sample `prun` call). Sourced by the two scripts below, not run
  directly.
- `submit_train.sh` — 20,000 events/sample, tag `train`.
- `submit_results.sh` — 100,000 events/sample, tag `results`.

## Naming scheme

Every output dataset is:

```
user.<nickname>.crbdt.<VERSION>.<train|results>.<label>.<STAMP>/
```

e.g. `user.rjanusia.crbdt.01.train.JZ4.20260914_101500/`, with the output
file inside named `AOD.crbdt.<VERSION>.<train|results>.<label>.pool.root`.
`VERSION` defaults to `01` (bump via `VERSION=02 ./submit_train.sh ...` for a
new attempt) — that's the token to filter Rucio datasets by attempt:

```
rucio list-dids "user.rjanusia:*.crbdt.01.*"
```

## Two things this session could NOT finish

I hit two hard blockers while putting this together and could not verify
either — **do not submit until both are resolved**:

1. **`resolved_datasets.json` does not exist yet.** The AMI MCP tool this
   session had access to needs an x509 identity linked in the gateway
   (https://mcp-portal.af.uchicago.edu/identities#identity-card-x509), and
   that link was never completed, so I could not trace any DAOD back to its
   parent HITS dataset from here. Run, on the UChicago node:
   ```
   lsetup pyAMI
   voms-proxy-init -voms atlas   # or reuse $HOME/x509proxy from submit_common.sh
   python3 resolve_datasets.py
   ```
   and fix anything it reports as unresolved before submitting.

2. **`RDO_BKG_DS` is unset.** All jobs share one pileup overlay RDO dataset
   (same pattern as `../HITS/submit.sh`, which uses a `PG_single_nu_Pt50`
   placeholder — deliberately *not* reused here, since that's a
   near-zero-physics placeholder pileup unsuitable for anything meant to
   match the real BDT training distribution). You need an official mc23a
   (`s4159`) low-mu minbias RDO consistent with `CONDTAG=OFLCOND-MC23-SDR-RUN3-11-02`.
   Find one (AMI web UI, or `rucio list-dids` against a known minbias DSID
   filtered to `s4159`) and export it:
   ```
   export RDO_BKG_DS="mc23_13p6TeV:mc23_13p6TeV.<DSID>.<...minbias...>.merge.RDO.e<...>_s4159_r<...>"
   ```
   Getting this wrong the way the campaign was gotten wrong before produces
   `EventInfoOverlay exeError 65` (see memory: grid-overlay-beamspot-mismatch)
   rather than silently-wrong physics, so a mismatched proxy tag should fail
   loudly rather than pollute training data — but verify it's genuinely
   mc23a before trusting a job that succeeds.

## Storage

`MAX_EVENTS` truncates each job's *output*, but `prun`'s `PAIRS_PER_JOB`
controls how many HITS (+ paired RDO_BKG) files go *into* each job — it does
not auto-size itself to guarantee `MAX_EVENTS` output events. Signal/HITS
files are ~10,000–20,000 events each based on samples.yaml's DAOD-level
averages, so `PAIRS_PER_JOB=1` (the default) likely covers a 20,000-event
train job (2 files if a single file falls short) and needs bumping for the
100,000-event results job. Background DAOD event counts in samples.yaml are
**post-filter** (see `background_xsec.filter_efficiency`), so they're not a
reliable estimate of raw HITS events/file — check the real number first:

```
rucio list-files <hits_ds> --long   # or: ami show dataset info -dataset=<hits_ds>
```

then set `PAIRS_PER_JOB` (env var) per run so each job's input safely covers
the target event count. Whatever you submit lands in your own scope/quota —
check it before a large `submit_results.sh` run:

```
rucio-admin account info <your account>   # or ask the AMI/Rucio MCP once x509 is linked
```

## Usage

```
export RDO_BKG_DS="..."             # see above, required
cd data_processing/grid/CalRatioBDT
python3 resolve_datasets.py         # once, produces resolved_datasets.json
DRY_RUN=1 ./submit_train.sh         # sanity-check the prun commands first
./submit_train.sh                   # 20,000 events/sample, tag=train
./submit_results.sh                 # 100,000 events/sample, tag=results
```

Both scripts accept `KIND_FILTER=signal` / `KIND_FILTER=background` to
submit only one half, and `BRANCH=<athena branch>` to pick a different
compiled build (defaults to `trigger_options`, built in `Athena/trigger_options/`;
`base_monitoring` and `pileup_monitoring` use `Athena/base_build` / `Athena/pileup_build`).
