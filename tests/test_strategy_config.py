"""
Tests for strategy configuration classes.

These tests verify that config objects can be instantiated with
default and custom parameters and that the frozen constraint holds.
"""

from __future__ import annotations

import pytest

from src.strategies.ema_cross import EMACrossConfig
from src.strategies.rsi_mean_reversion import RSIMeanReversionConfig


class TestEMACrossConfig:
    """Tests for EMACrossConfig."""

    def test_default_values(self) -> None:
        cfg = EMACrossConfig()
        assert cfg.fast_ema_period == 10
        assert cfg.slow_ema_period == 20
        assert cfg.trade_size == "1.0"
        assert cfg.sl_distance == "0.005"
        assert cfg.tp_distance == "0.010"

    def test_custom_values(self) -> None:
        cfg = EMACrossConfig(
            fast_ema_period=5,
            slow_ema_period=50,
            trade_size="0.5",
        )
        assert cfg.fast_ema_period == 5
        assert cfg.slow_ema_period == 50
        assert cfg.trade_size == "0.5"

    def test_frozen(self) -> None:
        cfg = EMACrossConfig()
        with pytest.raises(AttributeError):
            cfg.fast_ema_period = 99  # type: ignore[misc]


class TestRSIMeanReversionConfig:
    """Tests for RSIMeanReversionConfig."""

    def test_default_values(self) -> None:
        cfg = RSIMeanReversionConfig()
        assert cfg.rsi_period == 14
        assert cfg.overbought == 70.0
        assert cfg.oversold == 30.0

    def test_custom_values(self) -> None:
        cfg = RSIMeanReversionConfig(
            rsi_period=21,
            overbought=80.0,
            oversold=20.0,
        )
        assert cfg.rsi_period == 21
        assert cfg.overbought == 80.0
        assert cfg.oversold == 20.0
