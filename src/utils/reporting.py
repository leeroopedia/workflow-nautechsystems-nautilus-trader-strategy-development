"""
Backtest reporting utilities.

Functions for extracting and displaying performance statistics from
a completed BacktestEngine run.
"""

from __future__ import annotations

import logging
from typing import Any

from nautilus_trader.backtest.engine import BacktestEngine

logger = logging.getLogger(__name__)


def print_backtest_results(engine: BacktestEngine) -> dict[str, Any]:
    """Extract and print backtest results from a completed engine run.

    Parameters
    ----------
    engine : BacktestEngine
        The backtest engine after calling engine.run().

    Returns
    -------
    dict[str, Any]
        Dictionary containing key performance metrics.
    """
    # Generate reports via the trader
    trader = engine.trader

    # Account report
    account_report = trader.generate_account_report(
        venue=list(engine.kernel.cache.accounts())[0].id.get_issuer()
        if engine.kernel.cache.accounts()
        else None,
    )

    # Order fills report
    fills_report = trader.generate_order_fills_report()

    # Positions report
    positions_report = trader.generate_positions_report()

    # Print summary
    print("\n" + "=" * 60)
    print("BACKTEST RESULTS")
    print("=" * 60)

    if not account_report.empty:
        print("\n--- Account Report ---")
        print(account_report.to_string())

    if not fills_report.empty:
        print(f"\n--- Order Fills ({len(fills_report)} fills) ---")
        print(fills_report.to_string())

    if not positions_report.empty:
        print(f"\n--- Positions ({len(positions_report)} positions) ---")
        print(positions_report.to_string())

    print("\n" + "=" * 60)

    # Compile summary metrics
    result = engine.get_result()
    metrics: dict[str, Any] = {
        "total_orders": result.total_orders,
        "total_positions": result.total_positions,
        "stats_pnls": result.stats_pnls,
        "stats_returns": result.stats_returns,
    }

    logger.info("Backtest complete: %d orders, %d positions",
                result.total_orders, result.total_positions)

    return metrics
