"""
Tests for the configuration loader utility.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from src.config.loader import load_config


class TestLoadConfig:
    """Tests for load_config."""

    def test_load_yaml_file(self) -> None:
        content = "fast_ema_period: 10\nslow_ema_period: 20\ntrade_size: '0.01'\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            f.flush()
            cfg = load_config(f.name)

        assert cfg["fast_ema_period"] == 10
        assert cfg["slow_ema_period"] == 20

    def test_missing_file_raises(self) -> None:
        with pytest.raises(FileNotFoundError):
            load_config("/nonexistent/path.yaml")
