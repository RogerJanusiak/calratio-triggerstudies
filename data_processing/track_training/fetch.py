
import logging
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
def fetch_data(
    dataset: str = typer.Argument(
        ..., help="The data source (Rucio DID, URL, or local file path)"
    ),
    output: str = typer.Option(
        "training.parquet",
        "--output",
        "-o",
        help="Output file path",
    ),
    verbosity: int = typer.Option(
        0,
        "--verbose",
        "-v",
        count=True,
        help="Increase verbosity level (use -v for INFO, -vv for DEBUG)",
    ),
    ignore_cache: bool = typer.Option(
        False,
        "--ignore-cache",
        help="Ignore cache and fetch fresh data",
    ),
    count: int = typer.Option(
        None,
        "--count",
        "-n",
        help="Maximum number of tracks to output (default: no limit)",
    ),
    num_files: int = typer.Option(
        None,
        "--num-files",
        "-f",
        help="Number of files from the dataset to process (default: all files)",
    ),
):
    """
    Fetch data for track cut training. 

    Args:
        dataset (str): The data source (Rucio DID).
        output (str): Output file path.
        verbosity (int): Verbosity level (0: WARNING, 1: INFO, 2: DEBUG).
        ignore_cache (bool): Whether to ignore cache and fetch fresh data.
    """

    if dataset is None:
        raise ValueError("Dataset must be provided as a command-line argument.")

    set_logging(int(verbosity))

    from .query import RunConfig, run_fetch

    run_config = RunConfig(
        ignore_cache=ignore_cache,
        output=output,
        count=count,
        num_files=num_files,
    )

    logging.debug(f"RunConfig: {run_config}")

    run_fetch(dataset, run_config)



if __name__ == "__main__":
    app()

