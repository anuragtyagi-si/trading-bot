"""Walk-forward validation: fold construction, parameter sweeps and out-of-sample stitching.

Method (``docs/research/quant-methodology-gemini.md`` section 1.1): every parameter set of
a sweep is simulated once over the whole data set. For each fold the parameter set is
chosen on the in-sample slice only, by its Sharpe ratio averaged with its grid
neighbours (its own score counted twice), which favours a plateau over a peak, and its out-of-sample slice is appended to a
stitched out-of-sample curve. Because each simulation is continuous, positions and risk
state carry across fold boundaries.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np
import pandas as pd

from trading_bot.backtest.engine import BacktestResult, run_backtest
from trading_bot.backtest.metrics import compute_metrics, period_returns
from trading_bot.backtest.models import Trade
from trading_bot.backtest.validation import sharpe_per_period
from trading_bot.config.loader import Config


@dataclass(frozen=True)
class WalkForwardWindow:
    """One walk-forward fold as half-open row ranges ``[start, stop)``."""

    index: int
    train: tuple[int, int]
    test: tuple[int, int]


def walk_forward_splits(
    rows: int,
    train_size: int,
    test_size: int,
    step: int | None = None,
    anchored: bool = False,
    embargo: int = 0,
) -> list[WalkForwardWindow]:
    """Split ``rows`` observations into train/test folds.

    Rolling folds (default) use a fixed-length train window; ``anchored`` folds grow the
    train window from the first row. ``embargo`` rows are dropped between the end of a
    train window and the start of its test window so that trades spanning the boundary
    cannot leak. ``step`` (default ``test_size``) is how far the fold advances.
    """
    if train_size < 1 or test_size < 1 or embargo < 0:
        raise ValueError("train_size and test_size must be >= 1 and embargo >= 0")
    step = test_size if step is None else step
    if step < 1:
        raise ValueError("step must be >= 1")
    windows: list[WalkForwardWindow] = []
    start = 0
    while start + train_size + embargo + test_size <= rows:
        split = start + train_size
        test_start = split + embargo
        windows.append(
            WalkForwardWindow(
                index=len(windows),
                train=(0 if anchored else start, split),
                test=(test_start, test_start + test_size),
            )
        )
        start += step
    return windows


def parameter_grid(grid: dict[str, list[Any]]) -> list[dict[str, Any]]:
    """Expand ``{name: [values]}`` into every combination; an empty grid is one empty set."""
    names = list(grid)
    return [dict(zip(names, values, strict=True)) for values in product(*(grid[name] for name in names))]


def grid_neighbours(grid: dict[str, list[Any]]) -> list[list[int]]:
    """For each combination (in :func:`parameter_grid` order), the combinations one grid step away."""
    sizes = [len(values) for values in grid.values()]
    coordinates = list(product(*(range(size) for size in sizes)))
    position = {coordinate: index for index, coordinate in enumerate(coordinates)}
    neighbours: list[list[int]] = []
    for coordinate in coordinates:
        adjacent = []
        for axis in range(len(sizes)):
            for shift in (-1, 1):
                moved = list(coordinate)
                moved[axis] += shift
                if 0 <= moved[axis] < sizes[axis]:
                    adjacent.append(position[tuple(moved)])
        neighbours.append(adjacent)
    return neighbours


@dataclass(frozen=True)
class SweepResult:
    """One full-sample simulation per parameter set."""

    grid: dict[str, list[Any]]
    params: list[dict[str, Any]]
    results: list[BacktestResult]
    returns: pd.DataFrame

    def positive_neighbour_share(self) -> float | None:
        """Share of the best set's grid neighbours whose full-sample Sharpe is positive."""
        scores = [sharpe_per_period(self.returns[column]) for column in self.returns.columns]
        neighbours = grid_neighbours(self.grid)[int(np.argmax(scores))]
        if not neighbours:
            return None
        return sum(scores[index] > 0 for index in neighbours) / len(neighbours)


def run_sweep(
    config: Config,
    data: dict[str, pd.DataFrame],
    strategy: str,
    timeframe: str,
    grid: dict[str, list[Any]],
) -> SweepResult:
    """Backtest every combination of ``grid`` over ``data``."""
    params = parameter_grid(grid)
    results = [run_backtest(config, data, strategy, timeframe, params=combination) for combination in params]
    returns = pd.DataFrame({index: period_returns(result.equity_curve) for index, result in enumerate(results)})
    return SweepResult(grid, params, results, returns.fillna(0.0))


@dataclass(frozen=True)
class FoldResult:
    """Outcome of one fold: the chosen parameter set and its in/out-of-sample returns."""

    index: int
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    choice: int
    params: dict[str, Any]
    in_sample_return_pct: float
    out_of_sample_return_pct: float
    in_sample_sharpe: float
    out_of_sample_sharpe: float


@dataclass(frozen=True)
class WalkForwardReport:
    """Stitched out-of-sample result of a walk-forward run."""

    folds: list[FoldResult]
    equity_curve: pd.DataFrame
    trades: list[Trade]
    metrics: dict[str, float]
    efficiency: float

    @property
    def returns(self) -> pd.Series:
        """Stitched out-of-sample per-candle returns."""
        return period_returns(self.equity_curve)


def walk_forward(
    sweep: SweepResult,
    starting_equity: float,
    train_size: int,
    test_size: int,
    anchored: bool = False,
    embargo: int = 0,
) -> WalkForwardReport:
    """Select parameters in-sample fold by fold and stitch the out-of-sample slices.

    Walk-forward efficiency is the mean out-of-sample return per candle divided by the
    mean in-sample return per candle of the chosen sets (NaN when the in-sample return
    is not positive). Raises ``ValueError`` if the data is too short for one fold.
    """
    returns = sweep.returns
    windows = walk_forward_splits(len(returns), train_size, test_size, anchored=anchored, embargo=embargo)
    if not windows:
        raise ValueError(
            f"Not enough candles ({len(returns)}) for train={train_size} + embargo={embargo} + test={test_size}"
        )
    neighbours = grid_neighbours(sweep.grid)
    folds: list[FoldResult] = []
    stitched: list[pd.Series] = []
    trades: list[Trade] = []
    in_sample_means: list[float] = []
    for window in windows:
        train = returns.iloc[window.train[0] : window.train[1]]
        test = returns.iloc[window.test[0] : window.test[1]]
        scores = [sharpe_per_period(train[column]) for column in train.columns]
        smoothed = [
            float(np.mean([scores[index], scores[index], *(scores[other] for other in neighbours[index])]))
            for index in range(len(scores))
        ]
        choice = int(np.argmax(smoothed))
        chosen_test = test[choice]
        stitched.append(chosen_test)
        in_sample_means.append(float(train[choice].mean()))
        trades += [
            trade for trade in sweep.results[choice].trades if test.index[0] <= trade.entry_time <= test.index[-1]
        ]
        folds.append(
            FoldResult(
                index=window.index,
                test_start=test.index[0],
                test_end=test.index[-1],
                choice=choice,
                params=sweep.params[choice],
                in_sample_return_pct=100 * float((1 + train[choice]).prod() - 1),
                out_of_sample_return_pct=100 * float((1 + chosen_test).prod() - 1),
                in_sample_sharpe=scores[choice],
                out_of_sample_sharpe=sharpe_per_period(chosen_test),
            )
        )
    out_of_sample = pd.concat(stitched)
    equity = starting_equity * (1 + out_of_sample).cumprod()
    equity_curve = pd.DataFrame({"timestamp": equity.index, "equity": equity.to_numpy()})
    in_sample_mean = float(np.mean(in_sample_means))
    efficiency = float(out_of_sample.mean()) / in_sample_mean if in_sample_mean > 0 else math.nan
    return WalkForwardReport(
        folds=folds,
        equity_curve=equity_curve,
        trades=trades,
        metrics=compute_metrics(equity_curve, trades, starting_equity),
        efficiency=efficiency,
    )
