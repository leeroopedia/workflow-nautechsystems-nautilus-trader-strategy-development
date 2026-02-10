#!/usr/bin/env python3
"""
Run a backtest for a trading strategy.

Usage:
    python scripts/run_backtest.py --config config/ema_cross.yaml --data data/bars.csv
    python scripts/run_backtest.py --strategy ema_cross --data data/bars.csv
    python scripts/run_backtest.py --help

This script:
  1. Loads configuration from a YAML file (or uses defaults)
  2. Sets up a BacktestEngine with a simulated venue
  3. Loads historical bar data from CSV
  4. Runs the strategy against the data
  5. Prints performance results
"""

from __future__ import annotations

import argparse
import logging
import sys
from decimal import Decimal
from pathlib import Path

# Ensure the project root is on the Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nautilus_trader.backtest.engine import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig, LoggingConfig
from nautilus_trader.model import TraderId
from nautilus_trader.model.currencies import USD, USDT
from nautilus_trader.model.data import BarType
from nautilus_trader.model.enums import AccountType, OmsType
from nautilus_trader.model.identifiers import Venue
from nautilus_trader.model.objects import Money
from nautilus_trader.test_kit.providers import TestInstrumentProvider

from src.config.loader import load_config
from src.strategies.ema_cross import EMACrossConfig, EMACrossStrategy
from src.strategies.rsi_mean_reversion import RSIMeanReversionConfig, RSIMeanReversionStrategy
from src.utils.data import load_bars_from_csv
from src.utils.reporting import print_backtest_results

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# Currency lookup table
CURRENCIES = {
    "USD": USD,
    "USDT": USDT,
}


def build_engine(cfg: dict) -> BacktestEngine:
    """Create and configure a BacktestEngine from a config dict.

    Parameters
    ----------
    cfg : dict
        Parsed configuration dictionary.

    Returns
    -------
    BacktestEngine
        Configured engine ready for instrument/data/strategy addition.
    """
    log_level = cfg.get("log_level", "INFO")
    engine_config = BacktestEngineConfig(
        trader_id=TraderId("BACKTESTER-001"),
        logging=LoggingConfig(log_level=log_level),
    )
    engine = BacktestEngine(config=engine_config)

    # Parse venue parameters
    venue_name = cfg.get("venue", "SIM")
    oms = OmsType[cfg.get("oms_type", "NETTING")]
    acct = AccountType[cfg.get("account_type", "MARGIN")]

    balance_str = cfg.get("starting_balance", "100000 USDT")
    amount_str, currency_str = balance_str.split()
    currency = CURRENCIES.get(currency_str, USDT)
    balance = Money(Decimal(amount_str.replace("_", "")), currency)

    leverage = Decimal(str(cfg.get("default_leverage", 1)))

    engine.add_venue(
        venue=Venue(venue_name),
        oms_type=oms,
        account_type=acct,
        starting_balances=[balance],
        base_currency=currency,
        default_leverage=leverage,
    )

    return engine


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to a YAML configuration file.",
    )
    parser.add_argument(
        "--strategy",
        type=str,
        choices=["ema_cross", "rsi_mean_reversion"],
        default="ema_cross",
        help="Strategy to run (default: ema_cross).",
    )
    parser.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to a CSV file with bar data (columns: timestamp, open, high, low, close, volume).",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO).",
    )
    args = parser.parse_args()

    # Load configuration
    if args.config:
        cfg = load_config(args.config)
    else:
        cfg = {}

    strategy_type = cfg.get("strategy_type", args.strategy)
    cfg.setdefault("log_level", args.log_level)

    logger.info("Starting backtest | strategy=%s", strategy_type)

    # Build engine
    engine = build_engine(cfg)

    # Add instrument (use test provider for demonstration)
    instrument = TestInstrumentProvider.btcusdt_binance()
    engine.add_instrument(instrument)

    # Build strategy
    if strategy_type == "ema_cross":
        strategy_cfg = EMACrossConfig(
            instrument_id=cfg.get("instrument_id", str(instrument.id)),
            bar_type=cfg.get("bar_type", f"{instrument.id}-1-MINUTE-LAST-EXTERNAL"),
            fast_ema_period=int(cfg.get("fast_ema_period", 10)),
            slow_ema_period=int(cfg.get("slow_ema_period", 20)),
            trade_size=str(cfg.get("trade_size", "0.01")),
            sl_distance=str(cfg.get("sl_distance", "0.005")),
            tp_distance=str(cfg.get("tp_distance", "0.010")),
        )
        strategy = EMACrossStrategy(config=strategy_cfg)
    elif strategy_type == "rsi_mean_reversion":
        strategy_cfg = RSIMeanReversionConfig(
            instrument_id=cfg.get("instrument_id", str(instrument.id)),
            bar_type=cfg.get("bar_type", f"{instrument.id}-5-MINUTE-LAST-EXTERNAL"),
            rsi_period=int(cfg.get("rsi_period", 14)),
            overbought=float(cfg.get("overbought", 70.0)),
            oversold=float(cfg.get("oversold", 30.0)),
            trade_size=str(cfg.get("trade_size", "0.01")),
        )
        strategy = RSIMeanReversionStrategy(config=strategy_cfg)
    else:
        logger.error("Unknown strategy type: %s", strategy_type)
        sys.exit(1)

    engine.add_strategy(strategy)

    # Load data
    bar_type = BarType.from_str(strategy_cfg.bar_type)

    if args.data:
        bars = load_bars_from_csv(args.data, bar_type, instrument)
    else:
        logger.info("No --data provided, generating synthetic bars for demonstration")
        bars = _generate_synthetic_bars(bar_type, instrument)

    engine.add_data(bars)

    # Run backtest
    logger.info("Running backtest with %d bars...", len(bars))
    engine.run()

    # Print results
    metrics = print_backtest_results(engine)
    logger.info("Backtest finished | orders=%d | positions=%d",
                metrics["total_orders"], metrics["total_positions"])

    engine.dispose()


def _generate_synthetic_bars(bar_type: BarType, instrument) -> list:
    """Generate simple synthetic bar data for demonstration purposes.

    This creates a sine-wave price series so the strategy has data to
    process even without a real CSV file.
    """
    import numpy as np
    import pandas as pd
    from nautilus_trader.persistence.wranglers import BarDataWrangler

    n_bars = 1000
    timestamps = pd.date_range("2024-01-01", periods=n_bars, freq="1min", tz="UTC")

    # Create a sine-wave price pattern around 40000 (approximate BTC price)
    base_price = 40000.0
    amplitude = 500.0
    t = np.arange(n_bars)
    noise = np.random.default_rng(42).normal(0, 50, n_bars)
    mid = base_price + amplitude * np.sin(2 * np.pi * t / 200) + noise

    df = pd.DataFrame(
        {
            "open": mid - np.abs(noise) * 0.3,
            "high": mid + np.abs(noise) * 0.5 + 20,
            "low": mid - np.abs(noise) * 0.5 - 20,
            "close": mid + noise * 0.2,
            "volume": np.random.default_rng(42).uniform(0.5, 5.0, n_bars),
        },
        index=timestamps,
    )

    wrangler = BarDataWrangler(bar_type, instrument)
    return wrangler.process(df)


if __name__ == "__main__":
    main()
