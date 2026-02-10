#!/usr/bin/env python3
"""
Scaffold a new NautilusTrader strategy from a template.

Usage:
    python scripts/create_strategy.py MyMomentum
    python scripts/create_strategy.py BollingerBands --indicators ema,bollinger_bands
    python scripts/create_strategy.py --help

Generates:
    src/strategies/<name_snake>.py   — Strategy + Config classes
    config/<name_snake>.yaml         — Default configuration file
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

STRATEGY_TEMPLATE = '''\
"""
{display_name} Strategy

TODO: Describe the trading logic for this strategy.
"""

from __future__ import annotations

from decimal import Decimal

from nautilus_trader.config import StrategyConfig
from nautilus_trader.model.data import Bar, BarType
from nautilus_trader.model.enums import OrderSide, TimeInForce
from nautilus_trader.model.events import OrderFilled, PositionClosed, PositionOpened
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model.instruments import Instrument
from nautilus_trader.trading.strategy import Strategy


class {class_name}Config(StrategyConfig, frozen=True):
    """Configuration for the {display_name} strategy."""

    instrument_id: str = "BTCUSDT-PERP.BINANCE"
    bar_type: str = "BTCUSDT-PERP.BINANCE-1-MINUTE-LAST-EXTERNAL"
    trade_size: str = "1.0"


class {class_name}Strategy(Strategy):
    """TODO: Implement your strategy logic.

    Lifecycle hooks to implement:
      - on_start()      — subscribe to data, load instruments
      - on_bar()        — core signal generation
      - on_trade_tick()  — (optional) tick-level logic
      - on_order_filled() — track fills
      - on_position_opened/closed() — position lifecycle
      - on_stop()        — cancel orders, close positions
    """

    def __init__(self, config: {class_name}Config) -> None:
        super().__init__(config)
        self.instrument_id = InstrumentId.from_str(config.instrument_id)
        self.bar_type = BarType.from_str(config.bar_type)
        self.trade_size = Decimal(config.trade_size)
        self.instrument: Instrument | None = None

    def on_start(self) -> None:
        self.subscribe_bars(self.bar_type)
        self.instrument = self.cache.instrument(self.instrument_id)
        if self.instrument is None:
            self.log.error(f"Instrument {{self.instrument_id}} not found")
            return
        self.log.info("Strategy started")

    def on_bar(self, bar: Bar) -> None:
        # TODO: Implement your signal logic here
        pass

    def on_order_filled(self, event: OrderFilled) -> None:
        self.log.info(f"Filled: {{event.order_side.name}} {{event.last_qty}} @ {{event.last_px}}")

    def on_position_opened(self, event: PositionOpened) -> None:
        self.log.info(f"Position opened: {{event.position.side.name}}")

    def on_position_closed(self, event: PositionClosed) -> None:
        self.log.info(f"Position closed: pnl={{event.position.realized_pnl}}")

    def on_stop(self) -> None:
        self.cancel_all_orders(self.instrument_id)
        self.close_all_positions(self.instrument_id)
        self.log.info("Strategy stopped")

    def on_reset(self) -> None:
        self.instrument = None
'''

CONFIG_TEMPLATE = '''\
# {display_name} Strategy Configuration
# {"=" * (len(display_name) + 24)}

strategy_type: {snake_name}

# Instrument
instrument_id: "BTCUSDT-PERP.BINANCE"
bar_type: "BTCUSDT-PERP.BINANCE-1-MINUTE-LAST-EXTERNAL"

# Position sizing
trade_size: "0.01"

# Backtest engine
venue: "BINANCE"
oms_type: "NETTING"
account_type: "MARGIN"
starting_balance: "100000 USDT"
base_currency: "USDT"
default_leverage: 10

log_level: "INFO"
'''


def to_snake_case(name: str) -> str:
    """Convert CamelCase to snake_case."""
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\\1_\\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\\1_\\2", s1).lower()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "name",
        help="Strategy name in CamelCase (e.g. MyMomentum).",
    )
    args = parser.parse_args()

    class_name = args.name
    snake_name = to_snake_case(class_name)
    display_name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", class_name)

    strategy_path = PROJECT_ROOT / "src" / "strategies" / f"{snake_name}.py"
    config_path = PROJECT_ROOT / "config" / f"{snake_name}.yaml"

    if strategy_path.exists():
        print(f"Error: {strategy_path} already exists", file=sys.stderr)
        sys.exit(1)

    strategy_code = STRATEGY_TEMPLATE.format(
        display_name=display_name,
        class_name=class_name,
        snake_name=snake_name,
    )
    config_code = CONFIG_TEMPLATE.format(
        display_name=display_name,
        snake_name=snake_name,
    )

    strategy_path.write_text(strategy_code)
    config_path.write_text(config_code)

    print(f"Created strategy:  {strategy_path}")
    print(f"Created config:    {config_path}")
    print()
    print(f"Next steps:")
    print(f"  1. Implement your logic in {strategy_path}")
    print(f"  2. Adjust parameters in {config_path}")
    print(f"  3. Run: python scripts/run_backtest.py --config {config_path}")


if __name__ == "__main__":
    main()
