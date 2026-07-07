# Track Pileup Training

A pip-installable package that trains an XGBoost model to classify pileup tracks (`z0_pileup`) for the trigger track-cut model, from a `.parquet` file of track data (e.g. produced by the [`track-training`](../../data_processing/track_training) `fetch` command).

## Files

- **`pyproject.toml`** — Package definition. Installs the dependencies (`typer`, `pandas`, `pyarrow`, `xgboost`, `scikit-learn`, `matplotlib`) and registers the `train` console command.
- **`train.py`** — The Typer CLI. Takes the input file and output paths and hands off to `training.py`.
- **`training.py`** — The actual work:
  - Training hyperparameters (features, label, sample size, train/val split, XGBoost params, eval metric, boosting rounds, early stopping) are fixed as module-level constants, matching the original `cut_training` notebook.
  - `load_and_balance` — reads the fixed feature/label columns from the parquet file, subsamples, and balances classes by undersampling the majority class.
  - `train` — splits into train/validation sets, trains an XGBoost booster with early stopping, saves the model, and (optionally) saves diagnostic plots.
  - `save_plots` — saves the eval-metric curve and train/val score-distribution histograms as PNGs.

## Installation

From this directory:

```bash
pip install -e .
```

This installs the `train` command into your environment.

## Usage

```bash
train <INPUT_PARQUET> [OPTIONS]
```

Example:

```bash
train /path/to/training_data.parquet -o track_pileup_xgb.json
```

Save diagnostic plots alongside the model:

```bash
train /path/to/training_data.parquet -o track_pileup_xgb.json --plot-dir plots/
```

### Arguments and Options

| Option | Short | Default | Description |
|---|---|---|---|
| `INPUT_FILE` (argument) | | required | Parquet file containing the training data. |
| `--output` | `-o` | `track_pileup_xgb.json` | Path to save the trained model (XGBoost JSON format). |
| `--plot-dir` | | none | If set, save the metric curve and score-distribution plots to this directory. |
| `--verbose` | `-v` | warnings only | Increase logging: `-v` for INFO, `-vv` for DEBUG. |

### Training Parameters

Everything about how the model is trained — features (`pt`, `phi`, `eta`, `d0`, `qOverP`), label (`z0_pileup`), sample size (2,000,000), train/val split (0.2), class balancing, eval metric (`auc`), boosting rounds (500), early stopping (20 rounds), and XGBoost hyperparameters (`learning_rate=0.1`, `max_depth=6`, `subsample=0.8`, `colsample_bytree=0.8`) — is fixed as module-level constants at the top of `training.py`, matching the original `cut_training` notebook. Edit those constants directly to change how training runs.
