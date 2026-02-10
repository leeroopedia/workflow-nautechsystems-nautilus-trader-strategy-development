"""
Data loading utilities.

Helper functions for loading market data from CSV files and converting
them into NautilusTrader data objects via wranglers.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from nautilus_trader.model.data import Bar, BarType
from nautilus_trader.model.instruments import Instrument
from nautilus_trader.persistence.wranglers import BarDataWrangler

logger = logging.getLogger(__name__)


def load_bars_from_csv(
    csv_path: str | Path,
    bar_type: BarType,
    instrument: Instrument,
    timestamp_column: str = "timestamp",
    separator: str = ",",
) -> list[Bar]:
    """Load bar data from a CSV file and wrangle into NautilusTrader Bar objects.

    The CSV must contain columns: open, high, low, close, volume (and a
    timestamp column that will be used as the index).

    Parameters
    ----------
    csv_path : str | Path
        Path to the CSV file.
    bar_type : BarType
        The bar type specification.
    instrument : Instrument
        The instrument for price/size precision.
    timestamp_column : str
        Name of the timestamp column. Default "timestamp".
    separator : str
        CSV column separator. Default ",".

    Returns
    -------
    list[Bar]
        List of NautilusTrader Bar objects sorted by timestamp.
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    logger.info("Loading bars from %s", path)

    df = pd.read_csv(str(path), sep=separator)

    # Ensure required columns exist
    required = {"open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")

    # Parse timestamps and set as index
    df[timestamp_column] = pd.to_datetime(df[timestamp_column])
    df = df.set_index(timestamp_column)

    # Wrangle into Bar objects
    wrangler = BarDataWrangler(bar_type, instrument)
    bars = wrangler.process(df)

    logger.info("Loaded %d bars from %s", len(bars), path.name)
    return bars
