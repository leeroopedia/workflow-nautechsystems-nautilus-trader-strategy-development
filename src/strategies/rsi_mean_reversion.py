"""
RSI Mean Reversion Strategy

A mean-reversion strategy that buys when the RSI drops below an oversold
threshold and sells when the RSI rises above an overbought threshold.
Uses market orders for quick execution and simple position management.
"""

from __future__ import annotations

from decimal import Decimal

from nautilus_trader.config import StrategyConfig
from nautilus_trader.indicators.rsi import RelativeStrengthIndex
from nautilus_trader.model.data import Bar, BarType
from nautilus_trader.model.enums import OrderSide, TimeInForce
from nautilus_trader.model.events import OrderFilled, PositionClosed, PositionOpened
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model.instruments import Instrument
from nautilus_trader.trading.strategy import Strategy


class RSIMeanReversionConfig(StrategyConfig, frozen=True):
    """Configuration for the RSI mean-reversion strategy.

    Parameters
    ----------
    instrument_id : str
        The instrument ID to trade.
    bar_type : str
        The bar type to subscribe to.
    rsi_period : int
        Period for the RSI indicator. Default 14.
    overbought : float
        RSI level above which the instrument is considered overbought. Default 70.0.
    oversold : float
        RSI level below which the instrument is considered oversold. Default 30.0.
    trade_size : str
        Order quantity as a string. Default "1.0".
    """

    instrument_id: str = "BTCUSDT-PERP.BINANCE"
    bar_type: str = "BTCUSDT-PERP.BINANCE-1-MINUTE-LAST-EXTERNAL"
    rsi_period: int = 14
    overbought: float = 70.0
    oversold: float = 30.0
    trade_size: str = "1.0"


class RSIMeanReversionStrategy(Strategy):
    """A mean-reversion strategy based on the Relative Strength Index.

    Enters long when RSI falls below the oversold level and the portfolio
    is flat, and enters short when RSI rises above the overbought level.
    Exits when RSI returns to the neutral zone (between thresholds).
    """

    def __init__(self, config: RSIMeanReversionConfig) -> None:
        super().__init__(config)

        # Parse configuration
        self.instrument_id = InstrumentId.from_str(config.instrument_id)
        self.bar_type = BarType.from_str(config.bar_type)
        self.trade_size = Decimal(config.trade_size)
        self.overbought = config.overbought
        self.oversold = config.oversold

        # Create indicator
        self.rsi = RelativeStrengthIndex(config.rsi_period)

        # State tracking
        self.instrument: Instrument | None = None

    def on_start(self) -> None:
        """Called when the strategy is started."""
        self.register_indicator_for_bars(self.bar_type, self.rsi)
        self.subscribe_bars(self.bar_type)

        self.instrument = self.cache.instrument(self.instrument_id)
        if self.instrument is None:
            self.log.error(f"Instrument {self.instrument_id} not found in cache")
            return

        self.log.info(
            f"Strategy started | "
            f"rsi_period={self.rsi.period} | "
            f"overbought={self.overbought} | "
            f"oversold={self.oversold}"
        )

    def on_bar(self, bar: Bar) -> None:
        """Called on each new bar. Evaluates RSI for mean-reversion signals."""
        if not self.rsi.initialized:
            return

        if self.instrument is None:
            return

        rsi_value = self.rsi.value
        is_flat = self.portfolio.is_flat(self.instrument_id)
        net_position = self.portfolio.net_position(self.instrument_id)

        # Entry logic
        if is_flat:
            if rsi_value < self.oversold:
                self._submit_market_order(OrderSide.BUY)
            elif rsi_value > self.overbought:
                self._submit_market_order(OrderSide.SELL)

        # Exit logic: close when RSI returns to neutral zone
        elif net_position > 0 and rsi_value > self.overbought:
            # Long position, RSI overbought => take profit
            self._submit_market_order(OrderSide.SELL)
        elif net_position < 0 and rsi_value < self.oversold:
            # Short position, RSI oversold => take profit
            self._submit_market_order(OrderSide.BUY)

    def _submit_market_order(self, side: OrderSide) -> None:
        """Submit a market order.

        Parameters
        ----------
        side : OrderSide
            The order side (BUY or SELL).
        """
        if self.instrument is None:
            return

        quantity = self.instrument.make_qty(self.trade_size)
        order = self.order_factory.market(
            instrument_id=self.instrument_id,
            order_side=side,
            quantity=quantity,
            time_in_force=TimeInForce.GTC,
        )

        self.submit_order(order)
        self.log.info(f"Market order submitted | side={side.name} | qty={quantity}")

    def on_order_filled(self, event: OrderFilled) -> None:
        """Called when an order is filled."""
        self.log.info(
            f"Order filled | "
            f"side={event.order_side.name} | "
            f"qty={event.last_qty} | "
            f"price={event.last_px} | "
            f"rsi={self.rsi.value:.2f}"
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
        """Called when the strategy is stopped."""
        self.cancel_all_orders(self.instrument_id)
        self.close_all_positions(self.instrument_id)
        self.log.info("Strategy stopped — all orders cancelled, positions closed")

    def on_reset(self) -> None:
        """Called when the strategy is reset."""
        self.rsi.reset()
        self.instrument = None
