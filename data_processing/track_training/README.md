# Track Training

A pip-installable package that fetches Inner Detector track information from an AOD/DAOD and converts it to `.parquet` files ready for training the trigger track-cut model.

It uses [ServiceX](https://servicex.readthedocs.io/) with a [func_adl](https://github.com/iris-hep/func_adl) query to skim only the track variables needed from the dataset (rather than downloading the full xAOD), flattens the events into one row per track, adds pileup-labeling columns, and writes ZSTD-compressed parquet files.

## Files

- **`pyproject.toml`** — Package definition. Installs the dependencies (`typer`, `servicex`, `func_adl_servicex_xaodr25`, `uproot`, `awkward`, `numpy`) and registers the `fetch` console command.
- **`fetch.py`** — The Typer CLI. Parses the command-line options into a `RunConfig` and hands off to `query.py`.
- **`query.py`** — The actual work:
  - `download_raw_data` — builds the func_adl query (EventInfo + `InDetTrackParticles`) and submits it to ServiceX against the Rucio dataset.
  - `transform_to_training` — flattens events to per-track rows and adds the pileup label columns.
  - `run_fetch` — streams the ServiceX result files, applies the transform, and writes parquet output, splitting into a new file whenever ~4 GB of data has accumulated in memory.

## Installation

From this directory:

```bash
pip install -e .
```

This installs the `fetch` command into your environment.

### Prerequisites

- Python ≥ 3.10.
- A ServiceX configuration (`servicex.yaml` in your home or working directory) with a valid token for a ServiceX instance that can read the dataset. See the [ServiceX docs](https://servicex.readthedocs.io/en/latest/connect_servicex/).
- The dataset must be resolvable by Rucio from that ServiceX instance.

## Usage

```bash
fetch <DATASET> [OPTIONS]
```

Example:

```bash
fetch user.rjanusia:CalRatio_Emulation_AOD_v2 -o tracks.parquet -v
```

Quick test run (2 files from the dataset, at most 100k tracks, fresh fetch, debug logging):

```bash
fetch user.rjanusia:CalRatio_Emulation_AOD_v2 -f 2 -n 100000 --ignore-cache -vv
```

### Arguments and Options

| Option | Short | Default | Description |
|---|---|---|---|
| `DATASET` (argument) | | required | The Rucio DID of the dataset to fetch (e.g. `user.rjanusia:CalRatio_Emulation_AOD_v2`). |
| `--output` | `-o` | `training.parquet` | Output file path. A `_NNN` index is inserted before the extension (`training_000.parquet`, `training_001.parquet`, ...) since output is split into ~4 GB chunks. |
| `--num-files` | `-f` | all files | Only process this many files from the dataset. Useful for quick tests before a full run. |
| `--count` | `-n` | no limit | Stop after writing this many tracks. |
| `--ignore-cache` | | off | Ignore the local ServiceX cache and re-fetch the data from scratch. Use after the dataset or query has changed. |
| `--verbose` | `-v` | warnings only | Increase logging: `-v` for INFO (progress, entry/track counts), `-vv` for DEBUG. |

Note: ServiceX caches query results locally, so re-running the same command is fast and will not re-transform the data unless `--ignore-cache` is given.

## Output Format

One or more parquet files (ZSTD-compressed), one row per track, with the following columns:

### Track variables (from `InDetTrackParticles`)

| Column | Units | Description |
|---|---|---|
| `pt` | GeV | Transverse momentum |
| `eta` | | Pseudorapidity |
| `phi` | rad | Azimuthal angle |
| `m` | GeV | Mass |
| `e` | GeV | Energy |
| `rapidity` | | Rapidity |
| `charge` | e | Charge |
| `d0` | mm | Transverse impact parameter |
| `z0` | mm | Longitudinal impact parameter |
| `phi0` | rad | Azimuthal angle at perigee |
| `theta` | rad | Polar angle |
| `qOverP` | 1/MeV | Charge over momentum |
| `mcEventWeight` | | MC event weight (same for all tracks in an event) |

### Pileup labels (computed in `transform_to_training`)

| Column | Definition |
|---|---|
| `gev_pileup` | 1 if `pt < 2` GeV, else 0 |
| `z0_pileup` | 1 if `abs(z0 * sin(theta)) > 50` mm, else 0 |
| `gev_z0_pileup` | 1 if either `gev_pileup` or `z0_pileup` is 1 |

These serve as the training labels for the pileup track classification.

## Reading the Output

```python
import awkward as ak

tracks = ak.from_parquet("training_000.parquet")
# or with pandas:
import pandas as pd
df = pd.read_parquet("training_000.parquet")
```
