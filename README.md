# NautilusTrader Strategy Development

> Build, test, and validate custom algorithmic trading strategies using NautilusTrader's event-driven framework.

## Overview

### What is this?

A structured workflow for developing trading strategies with [NautilusTrader](https://github.com/nautechsystems/nautilus_trader). It provides ready-to-use strategy templates (EMA crossover, RSI mean-reversion), a backtest runner, and a scaffolding tool for creating new strategies — all following NautilusTrader's event-driven lifecycle pattern.

### Why use this?

Writing a NautilusTrader strategy from scratch requires understanding the `Strategy` base class lifecycle, data subscription model, order factory API, and backtest engine setup. This workflow provides:

- **Working examples** of two common strategy patterns (trend-following and mean-reversion)
- **A backtest runner** that handles engine configuration, data loading, and result reporting
- **A scaffolding tool** that generates strategy boilerplate so you can focus on trading logic
- **YAML-driven configuration** for reproducible experiments without code changes

### When to use this?

Use this workflow when you want to:

- Implement a new algorithmic trading strategy for NautilusTrader
- Backtest a strategy idea against historical bar data
- Learn NautilusTrader's strategy development patterns by studying working examples

**Example use cases:**

- Building an EMA crossover strategy with bracket orders (stop-loss + take-profit)
- Developing a mean-reversion strategy using RSI overbought/oversold signals
- Prototyping any custom strategy and validating it via backtest before live deployment

---

## Quick Start

### Prerequisites

- Python 3.10+
- NautilusTrader >= 1.200.0

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-nautechsystems-nautilus-trader-strategy-development.git
cd workflow-nautechsystems-nautilus-trader-strategy-development
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run the EMA crossover backtest with synthetic data
python scripts/run_backtest.py --strategy ema_cross

# Run with a config file
python scripts/run_backtest.py --config config/ema_cross.yaml

# Run with your own CSV data
python scripts/run_backtest.py --config config/ema_cross.yaml --data data/bars.csv

# Run the RSI mean-reversion strategy
python scripts/run_backtest.py --strategy rsi_mean_reversion
```

---

## Project Structure

```
workflow-nautechsystems-nautilus-trader-strategy-development/
├── README.md
├── requirements.txt
├── .gitignore
├── config/                         # YAML configuration files
│   ├── ema_cross.yaml              # EMA crossover parameters
│   └── rsi_mean_reversion.yaml     # RSI mean-reversion parameters
├── src/
│   ├── __init__.py
│   ├── strategies/                 # Strategy implementations
│   │   ├── __init__.py
│   │   ├── ema_cross.py            # EMA crossover strategy + config
│   │   └── rsi_mean_reversion.py   # RSI mean-reversion strategy + config
│   ├── config/                     # Configuration utilities
│   │   ├── __init__.py
│   │   └── loader.py               # YAML config loader
│   ├── indicators/                 # Indicator utilities (extensible)
│   │   └── __init__.py
│   └── utils/                      # Shared helpers
│       ├── __init__.py
│       ├── data.py                 # CSV bar data loader
│       └── reporting.py            # Backtest result reporting
├── scripts/                        # Entry points
│   ├── run_backtest.py             # Run a strategy backtest
│   └── create_strategy.py          # Scaffold a new strategy
├── tests/                          # Unit tests
│   ├── __init__.py
│   ├── test_strategy_config.py     # Config class tests
│   └── test_config_loader.py       # Config loader tests
└── data/                           # Market data (user-provided)
```

**Why this structure?** Trading strategy projects benefit from separating strategy logic (`src/strategies/`) from infrastructure (`src/utils/`, `src/config/`) and entry points (`scripts/`). Configuration lives in YAML files so parameters can be changed without touching code. This mirrors NautilusTrader's own example layout and scales well as you add more strategies.

---

## Configuration

Each strategy has a corresponding YAML file in `config/`. The backtest runner reads these files and passes the parameters to the appropriate strategy config class.

### Key Parameters — EMA Crossover

| Parameter | Description | Default |
|-----------|-------------|---------|
| `instrument_id` | Instrument to trade | `BTCUSDT-PERP.BINANCE` |
| `bar_type` | Bar type specification | `...-1-MINUTE-LAST-EXTERNAL` |
| `fast_ema_period` | Fast EMA lookback period | `10` |
| `slow_ema_period` | Slow EMA lookback period | `20` |
| `trade_size` | Order quantity | `0.01` |
| `sl_distance` | Stop-loss distance (fraction of price) | `0.005` |
| `tp_distance` | Take-profit distance (fraction of price) | `0.010` |

### Key Parameters — RSI Mean Reversion

| Parameter | Description | Default |
|-----------|-------------|---------|
| `rsi_period` | RSI lookback period | `14` |
| `overbought` | RSI overbought threshold | `70.0` |
| `oversold` | RSI oversold threshold | `30.0` |
| `trade_size` | Order quantity | `0.01` |

### Backtest Engine Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `venue` | Simulated exchange name | `BINANCE` |
| `oms_type` | Order management system type | `NETTING` |
| `account_type` | Account type | `MARGIN` |
| `starting_balance` | Initial balance | `100000 USDT` |
| `default_leverage` | Leverage multiplier | `10` |

---

## Detailed Usage

### Step-by-Step Guide

The NautilusTrader strategy development workflow follows seven steps:

1. **Define strategy configuration** — Create a `StrategyConfig` subclass with typed parameters (see `src/strategies/ema_cross.py:EMACrossConfig`)
2. **Implement the strategy class** — Inherit from `Strategy`, initialize indicators in `__init__`
3. **Implement `on_start()`** — Subscribe to data feeds, load instruments from cache, register indicators
4. **Implement data handlers** — Write signal logic in `on_bar()`, `on_trade_tick()`, or `on_quote_tick()`
5. **Implement order/position handlers** — React to fills and position changes in `on_order_filled()`, `on_position_opened()`, `on_position_closed()`
6. **Implement `on_stop()`** — Cancel orders and close positions for clean shutdown
7. **Validate with backtest** — Run the strategy through `BacktestEngine` and review results

### Creating a New Strategy

```bash
# Scaffold a new strategy called "BollingerBounce"
python scripts/create_strategy.py BollingerBounce
```

This generates:
- `src/strategies/bollinger_bounce.py` — Strategy skeleton with all lifecycle hooks
- `config/bollinger_bounce.yaml` — Default configuration

Then implement your logic in the `on_bar()` method and run:

```bash
python scripts/run_backtest.py --config config/bollinger_bounce.yaml
```

### Using Your Own Data

Prepare a CSV file with these columns: `timestamp`, `open`, `high`, `low`, `close`, `volume`. Then:

```bash
python scripts/run_backtest.py --config config/ema_cross.yaml --data path/to/bars.csv
```

### Advanced Options

```bash
# Debug logging for detailed event tracing
python scripts/run_backtest.py --strategy ema_cross --log-level DEBUG

# See all options
python scripts/run_backtest.py --help
```

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

This project follows NautilusTrader conventions:
- Type hints on all function signatures
- Docstrings on public classes and methods
- `from __future__ import annotations` for modern type syntax

---

## References

- [NautilusTrader GitHub Repository](https://github.com/nautechsystems/nautilus_trader)
- [NautilusTrader Documentation](https://nautilustrader.io/docs)
- [NautilusTrader Strategy API](https://nautilustrader.io/docs/api_reference/trading/strategy)
- [NautilusTrader Backtest Examples](https://github.com/nautechsystems/nautilus_trader/tree/develop/examples/backtest)

---

## License

MIT
