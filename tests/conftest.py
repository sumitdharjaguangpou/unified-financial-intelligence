import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def make_ohlcv(bars=400, drift=0.0005, noise=0.01, seed=1):
    """Synthetic prices for tests only; the application never generates data."""
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(drift, noise, bars)))
    open_ = np.r_[close[0], close[:-1]]
    index = pd.bdate_range("2023-01-02", periods=bars)
    return pd.DataFrame({
        "Open": open_, "High": np.maximum(open_, close) * 1.01,
        "Low": np.minimum(open_, close) * 0.99, "Close": close,
        "Volume": rng.integers(100_000, 1_000_000, bars).astype(float),
    }, index=index)


@pytest.fixture
def ohlcv():
    return make_ohlcv()
