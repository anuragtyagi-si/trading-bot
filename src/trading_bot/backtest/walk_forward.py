"""Walk-forward train/test window helper."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class WalkForwardWindow:
    """One walk-forward fold: fit on ``train``, evaluate out-of-sample on ``test``."""

    index: int
    train: pd.DataFrame
    test: pd.DataFrame


def walk_forward_splits(
    candles: pd.DataFrame, train_size: int, test_size: int, step: int | None = None
) -> list[WalkForwardWindow]:
    """Split ``candles`` into rolling, non-overlapping-in-time train/test folds.

    Each test window starts immediately after its train window, so no test candle is
    ever part of the data used to tune on that fold. ``step`` (default ``test_size``)
    is how far the window advances between folds.
    """
    if train_size < 1 or test_size < 1:
        raise ValueError("train_size and test_size must be >= 1")
    step = test_size if step is None else step
    if step < 1:
        raise ValueError("step must be >= 1")
    windows: list[WalkForwardWindow] = []
    start = 0
    while start + train_size + test_size <= len(candles):
        split = start + train_size
        windows.append(
            WalkForwardWindow(
                index=len(windows),
                train=candles.iloc[start:split].reset_index(drop=True),
                test=candles.iloc[split : split + test_size].reset_index(drop=True),
            )
        )
        start += step
    return windows
