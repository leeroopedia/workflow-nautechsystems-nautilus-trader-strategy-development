"""
EMA Crossover Strategy

A trend-following strategy that generates buy/sell signals when a fast
exponential moving average crosses above or below a slow exponential
moving average. Includes position sizing and risk management via
bracket orders (entry + stop-loss + take-profit).
"""

from __future__ import annotations

from decimal import Decimal

from nautilus_trader.config import StrategyConfig
from nautilus_trader.indicators.average.ema import ExponentialMovingAverage
from nautilus_trader.model.data import Bar, BarType
from nautilus_trader.model.enums import OrderSide, TimeInForce
from nautilus_trader.model.events import OrderFilled, PositionClosed, PositionOpened
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model.instruments import Instrument
from nautilus_trader.trading.strategy import Strategy


class EMACrossConfig(StrategyConfig, frozen=True):
    """Configuration for the EMA crossover strategy.

    Parameters
    ----------
    instrument_id : str
        The instrument ID to trade (e.g. "BTCUSDT-PERP.BINANCE").
    bar_type : str
        The bar type to subscribe to (e.g. "BTCUSDT-PERP.BINANCE-1-MINUTE-LAST-EXTERNAL").
    fast_ema_period : int
        Period for the fast EMA. Default 10.
    slow_ema_period : int
        Period for the slow EMA. Default 20.
    trade_size : str
        Order quantity as a string (e.g. "0.01"). Default "1.0".
    sl_distance : str
        Stop-loss distance from entry price as a decimal string. Default "0.005" (0.5%).
    tp_distance : str
        Take-profit distance from entry price as a decimal string. Default "0.010" (1.0%).
    """

    instrument_id: str = "BTCUSDT-PERP.BINANCE"
    bar_type: str = "BTCUSDT-PERP.BINANCE-1-MINUTE-LAST-EXTERNAL"
    fast_ema_period: int = 10
    slow_ema_period: int = 20
    trade_size: str = "1.0"
    sl_distance: str = "0.005"
    tp_distance: str = "0.010"


class EMACrossStrategy(Strategy):
    """A dual-EMA crossover trend-following strategy.

    Enters long when the fast EMA crosses above the slow EMA,
    and enters short when the fast EMA crosses below the slow EMA.
    Each entry uses a bracket order with stop-loss and take-profit levels.
    """

    def __init__(self, config: EMACrossConfig) -> None:
        super().__init__(config)

        # Parse configuration
        self.instrument_id = InstrumentId.from_str(config.instrument_id)
        self.bar_type = BarType.from_str(config.bar_type)
        self.trade_size = Decimal(config.trade_size)
        self.sl_distance = Decimal(config.sl_distance)
        self.tp_distance = Decimal(config.tp_distance)

        # Create indicators
        self.fast_ema = ExponentialMovingAverage(config.fast_ema_period)
        self.slow_ema = ExponentialMovingAverage(config.slow_ema_period)

        # State tracking
        self.instrument: Instrument | None = None

    def on_start(self) -> None:
        """Called when the strategy is started."""
        # Register indicators for automatic updates on each bar
        self.register_indicator_for_bars(self.bar_type, self.fast_ema)
        self.register_indicator_for_bars(self.bar_type, self.slow_ema)

        # Subscribe to bar data
        self.subscribe_bars(self.bar_type)

        # Load instrument from cache for price/size precision
        self.instrument = self.cache.instrument(self.instrument_id)
        if self.instrument is None:
            self.log.error(f"Instrument {self.instrument_id} not found in cache")
            return

        self.log.info(
            f"Strategy started | "
            f"fast_ema={self.fast_ema.period} | "
            f"slow_ema={self.slow_ema.period} | "
            f"trade_size={self.trade_size}"
        )

    def on_bar(self, bar: Bar) -> None:
        """Called on each new bar.

        This is the core signal generation method. It checks for EMA crossovers
        and submits bracket orders when conditions are met.
        """
        # Wait for indicators to warm up
        if not self.fast_ema.initialized or not self.slow_ema.initialized:
            return

        if self.instrument is None:
            return

        # Calculate crossover state
        fast_value = self.fast_ema.value
        slow_value = self.slow_ema.value
        is_fast_above = fast_value > slow_value

        # Check current position state
        is_flat = self.portfolio.is_flat(self.instrument_id)

        if is_flat:
            # Generate entry signals on crossover
            if is_fast_above:
                self._enter_position(OrderSide.BUY, bar)
            else:
                self._enter_position(OrderSide.SELL, bar)

    def _enter_position(self, side: OrderSide, bar: Bar) -> None:
        """Submit a bracket order to enter a position.

        Parameters
        ----------
        side : OrderSide
            BUY for long, SELL for short.
        bar : Bar
            The current bar, used for price reference.
        """
        if self.instrument is None:
            return

        price = bar.close
        quantity = self.instrument.make_qty(self.trade_size)

        if side == OrderSide.BUY:
            sl_price = self.instrument.make_price(
                price * (1 - self.sl_distance)
            )
            tp_price = self.instrument.make_price(
                price * (1 + self.tp_distance)
            )
        else:
            sl_price = self.instrument.make_price(
                price * (1 + self.sl_distance)
            )
            tp_price = self.instrument.make_price(
                price * (1 - self.tp_distance)
            )

        bracket = self.order_factory.bracket(
            instrument_id=self.instrument_id,
            order_side=side,
            quantity=quantity,
            time_in_force=TimeInForce.GTC,
            sl_trigger_price=sl_price,
            tp_price=tp_price,
        )

        self.submit_order_list(bracket)

        self.log.info(
            f"Bracket order submitted | "
            f"side={side.name} | "
            f"qty={quantity} | "
            f"sl={sl_price} | "
            f"tp={tp_price}"
        )

    def on_order_filled(self, event: OrderFilled) -> None:
        """Called when an order is filled."""
        self.log.info(
            f"Order filled | "
            f"instrument={event.instrument_id} | "
            f"side={event.order_side.name} | "
            f"qty={event.last_qty} | "
            f"price={event.last_px}"
        )

    def on_position_opened(self, event: PositionOpened) -> None:
        """Called when a new position is opened."""
        self.log.info(
            f"Position opened | "
            f"side={event.position.side.name} | "
            f"qty={event.position.quantity}"
        )

    def on_position_closed(self, event: PositionClosed) -> None:
        """Called when a position is fully closed."""
        self.log.info(
            f"Position closed | "
            f"realized_pnl={event.position.realized_pnl}"
        )

    def on_stop(self) -> None:
        """Called when the strategy is stopped. Cancels orders and closes positions."""
        self.cancel_all_orders(self.instrument_id)
        self.close_all_positions(self.instrument_id)
        self.log.info("Strategy stopped — all orders cancelled, positions closed")

    def on_reset(self) -> None:
        """Called when the strategy is reset."""
        self.fast_ema.reset()
        self.slow_ema.reset()
        self.instrument = None
