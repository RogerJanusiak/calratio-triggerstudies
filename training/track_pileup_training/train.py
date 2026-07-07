import logging
from pathlib import Path
from typing import Optional

import typer

app = typer.Typer()


def set_logging(verbosity: int) -> None:
    """
    Set logging level based on verbosity.

    Args:
        verbosity (int): Verbosity level (0: WARNING, 1: INFO, 2: DEBUG).
    """
    level = (
        logging.WARNING
        if verbosity == 0
        else logging.INFO if verbosity == 1 else logging.DEBUG
    )
    logging.basicConfig(level=level, force=True)

    for h in logging.getLogger().handlers:
        h.setLevel(level)


@app.command()
def train(
    input_file: Path = typer.Argument(
        ..., exists=True, help="Parquet file containing the training data"
    ),
    output: Path = typer.Option(
        Path("track_pileup_xgb.json"),
        "--output",
        "-o",
        help="Path to save the trained model (XGBoost JSON format)",
    ),
    plot_dir: Optional[Path] = typer.Option(
        None,
        "--plot-dir",
        help="If set, save the metric curve and score-distribution plots here",
    ),
    verbosity: int = typer.Option(
        0,
        "--verbose",
        "-v",
        count=True,
        help="Increase verbosity level (use -v for INFO, -vv for DEBUG)",
    ),
):
    """
    Train an XGBoost model to classify pileup tracks.

    Training hyperparameters (features, label, sample size, split, XGBoost
    params, metric, boosting rounds) are fixed in training.py to match the
    original cut_training notebook.

    Args:
        input_file (Path): Parquet file containing the training data.
        output (Path): Path to save the trained model.
    """
    set_logging(verbosity)

    from .training import train as run_train

    run_train(input_file, output, plot_dir)


if __name__ == "__main__":
    app()
