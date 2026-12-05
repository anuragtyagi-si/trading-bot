"""Anti-overfitting statistics and promotion gates.

Implements the kill gates of ``docs/research/strategy-research-grok.md`` (section 6) and
``docs/research/quant-methodology-gemini.md`` (sections 1.3, 2.4 and 6):

* Deflated Sharpe Ratio (Bailey and Lopez de Prado, 2014);
* Probability of Backtest Overfitting by combinatorially symmetric cross-validation
  (Bailey, Borwein, Lopez de Prado and Zhu, 2015);
* a research trial log, so the Sharpe is deflated by every configuration ever tried;
* pass/fail gates. A strategy with a failed or missing gate is flagged, never promoted.
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from statistics import NormalDist, pvariance
from typing import Any

import numpy as np
import pandas as pd

from trading_bot.backtest.metrics import TOP_TRADES
from trading_bot.config.loader import ValidationConfig

EULER_GAMMA = 0.5772156649015329
TRIAL_LOG_COLUMNS = ["logged_at_utc", "strategy", "symbols", "timeframe", "data_id", "params", "sharpe", "observations"]
_NORMAL = NormalDist()


def sharpe_per_period(returns: pd.Series | np.ndarray) -> float:
    """Non-annualised Sharpe ratio of per-period returns (0 when undefined)."""
    values = np.asarray(returns, dtype=float)
    if len(values) < 2:
        return 0.0
    deviation = values.std(ddof=1)
    return float(values.mean() / deviation) if deviation > 0 else 0.0


def expected_max_sharpe(trial_variance: float, n_trials: int) -> float:
    """Expected best per-period Sharpe among ``n_trials`` unskilled trials."""
    if n_trials <= 1 or trial_variance <= 0:
        return 0.0
    best = (1 - EULER_GAMMA) * _NORMAL.inv_cdf(1 - 1 / n_trials) + EULER_GAMMA * _NORMAL.inv_cdf(
        1 - 1 / (n_trials * math.e)
    )
    return math.sqrt(trial_variance) * best


def deflated_sharpe_ratio(returns: pd.Series | np.ndarray, n_trials: int = 1, trial_variance: float = 0.0) -> float:
    """Probability that the true Sharpe is positive after deflating for selection bias.

    ``returns`` are per-period returns of the chosen configuration, ``n_trials`` the number
    of configurations tried and ``trial_variance`` the variance of their per-period
    Sharpe ratios. Skewness and kurtosis of the returns are accounted for. With one trial
    this is the probabilistic Sharpe ratio against zero.
    """
    values = np.asarray(returns, dtype=float)
    observations = len(values)
    deviation = values.std(ddof=1) if observations > 1 else 0.0
    if observations < 3 or deviation == 0:
        return 0.0
    sharpe = values.mean() / deviation
    centred = (values - values.mean()) / values.std(ddof=0)
    skew = float((centred**3).mean())
    kurtosis = float((centred**4).mean())
    variance_term = 1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2
    if variance_term <= 0:
        return 0.0
    benchmark = expected_max_sharpe(trial_variance, n_trials)
    return _NORMAL.cdf((sharpe - benchmark) * math.sqrt(observations - 1) / math.sqrt(variance_term))


def probability_of_backtest_overfitting(trial_returns: pd.DataFrame, blocks: int = 8) -> float:
    """PBO: how often the in-sample best configuration lands below the out-of-sample median.

    ``trial_returns`` has one column of per-period returns per configuration. Rows are cut
    into ``blocks`` consecutive blocks; every way of using half of them in-sample and the
    rest out-of-sample is evaluated. Returns NaN with fewer than two configurations or
    fewer rows than twice the number of blocks.
    """
    matrix = trial_returns.to_numpy(dtype=float)
    rows, trials = matrix.shape
    if trials < 2 or rows < 2 * blocks:
        return math.nan
    parts = np.array_split(np.arange(rows), blocks)
    below_median = 0
    total = 0
    for chosen in combinations(range(blocks), blocks // 2):
        in_sample = np.concatenate([parts[index] for index in chosen])
        out_sample = np.concatenate([parts[index] for index in range(blocks) if index not in chosen])
        in_scores = _column_sharpes(matrix[in_sample])
        out_scores = _column_sharpes(matrix[out_sample])
        winner = int(np.argmax(in_scores))
        rank = (out_scores < out_scores[winner]).sum() + 0.5 * (out_scores == out_scores[winner]).sum()
        below_median += rank / trials <= 0.5
        total += 1
    return below_median / total


def _column_sharpes(matrix: np.ndarray) -> np.ndarray:
    deviation = matrix.std(axis=0, ddof=1)
    return np.divide(matrix.mean(axis=0), deviation, out=np.zeros(matrix.shape[1]), where=deviation > 0)


class TrialLog:
    """Append-only CSV of every configuration backtested, keyed by strategy and data set."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def record(
        self,
        strategy: str,
        symbols: list[str],
        timeframe: str,
        data_id: str,
        params: dict[str, Any],
        returns: pd.Series,
    ) -> None:
        """Log one trial; an identical configuration on identical data is logged once."""
        row = {
            "logged_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "strategy": strategy,
            "symbols": "|".join(sorted(symbols)),
            "timeframe": timeframe,
            "data_id": data_id,
            "params": json.dumps(params, sort_keys=True, default=str),
            "sharpe": f"{sharpe_per_period(returns):.10f}",
            "observations": str(len(returns)),
        }
        identity = [row[column] for column in TRIAL_LOG_COLUMNS[1:6]]
        if any([existing[column] for column in TRIAL_LOG_COLUMNS[1:6]] == identity for existing in self._rows()):
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        is_new = not self.path.is_file()
        with self.path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=TRIAL_LOG_COLUMNS)
            if is_new:
                writer.writeheader()
            writer.writerow(row)

    def stats(self, strategy: str, symbols: list[str], timeframe: str, data_id: str) -> tuple[int, float]:
        """Return (number of trials, variance of their Sharpe ratios) for one research question."""
        key = [strategy, "|".join(sorted(symbols)), timeframe, data_id]
        sharpes = [
            float(row["sharpe"]) for row in self._rows() if [row[column] for column in TRIAL_LOG_COLUMNS[1:5]] == key
        ]
        return len(sharpes), pvariance(sharpes) if len(sharpes) > 1 else 0.0

    def _rows(self) -> list[dict[str, str]]:
        if not self.path.is_file():
            return []
        with self.path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))


def data_fingerprint(data: dict[str, pd.DataFrame]) -> str:
    """Short identifier of the candles used: rows and time span per symbol."""
    parts = [
        f"{symbol}:{len(candles)}:{candles['timestamp'].iloc[0]:%Y%m%d%H%M}-{candles['timestamp'].iloc[-1]:%Y%m%d%H%M}"
        for symbol, candles in sorted(data.items())
    ]
    return ";".join(parts)


@dataclass(frozen=True)
class GateResult:
    """One promotion gate. ``passed`` is None when the gate could not be evaluated."""

    name: str
    passed: bool | None
    value: str
    requirement: str

    @property
    def status(self) -> str:
        """``PASS``, ``FAIL`` or ``NOT RUN``."""
        if self.passed is None:
            return "NOT RUN"
        return "PASS" if self.passed else "FAIL"


def evaluate_gates(
    metrics: dict[str, float],
    thresholds: ValidationConfig,
    dsr: float,
    n_trials: int,
    out_of_sample: bool,
    pbo: float | None = None,
    wfe: float | None = None,
    positive_neighbour_share: float | None = None,
) -> list[GateResult]:
    """Evaluate every promotion gate for a run.

    ``metrics`` should be the stitched out-of-sample metrics of a walk-forward run; for a
    plain backtest (``out_of_sample`` False) the out-of-sample, PBO, WFE and parameter
    neighbourhood gates are reported as not run.
    """

    def optional(name: str, value: float | None, passed: bool, requirement: str) -> GateResult:
        if value is None or math.isnan(value):
            return GateResult(name, None, "n/a", requirement)
        return GateResult(name, passed, f"{value:.2f}", requirement)

    sharpe = metrics["sharpe_ratio"] if out_of_sample else None
    return [
        GateResult(
            f"Deflated Sharpe ratio ({n_trials} logged trial{'s' if n_trials != 1 else ''})",
            dsr > thresholds.min_dsr,
            f"{dsr:.3f}",
            f"> {thresholds.min_dsr:g}",
        ),
        optional(
            "Probability of backtest overfitting",
            pbo,
            pbo is not None and pbo < thresholds.max_pbo,
            f"< {thresholds.max_pbo:g}",
        ),
        optional(
            "Walk-forward efficiency",
            wfe,
            wfe is not None and wfe >= thresholds.min_wfe,
            f">= {thresholds.min_wfe:g}",
        ),
        optional(
            "Out-of-sample Sharpe after costs",
            sharpe,
            sharpe is not None and sharpe >= thresholds.min_oos_sharpe,
            f">= {thresholds.min_oos_sharpe:g}",
        ),
        optional(
            "Parameter neighbourhood (share of neighbours with positive Sharpe)",
            positive_neighbour_share,
            positive_neighbour_share is not None and positive_neighbour_share >= thresholds.min_positive_neighbour_share,
            f">= {thresholds.min_positive_neighbour_share:g}",
        ),
        GateResult(
            "Max drawdown %",
            metrics["max_drawdown_pct"] <= thresholds.max_drawdown_pct,
            f"{metrics['max_drawdown_pct']:.2f}",
            f"<= {thresholds.max_drawdown_pct:g}",
        ),
        GateResult(
            "Closed trades",
            metrics["trade_count"] >= thresholds.min_trades,
            f"{metrics['trade_count']:.0f}",
            f">= {thresholds.min_trades}",
        ),
        GateResult(
            "t-statistic of trade R multiples",
            metrics["t_stat"] > thresholds.min_t_stat,
            f"{metrics['t_stat']:.2f}",
            f"> {thresholds.min_t_stat:g}",
        ),
        GateResult(
            "Post-tax profit factor (Ledger B)",
            metrics["post_tax_profit_factor"] >= thresholds.min_post_tax_profit_factor,
            f"{metrics['post_tax_profit_factor']:.2f}",
            f">= {thresholds.min_post_tax_profit_factor:g}",
        ),
        GateResult(
            f"Profit without the {TOP_TRADES} best trades",
            metrics["profit_ex_top_trades"] > 0,
            f"{metrics['profit_ex_top_trades']:,.2f}",
            "> 0",
        ),
        GateResult(
            "Cost drag % of winning-trade profit",
            metrics["cost_drag_pct"] <= thresholds.max_cost_drag_pct and metrics["trade_count"] > 0,
            f"{metrics['cost_drag_pct']:.2f}",
            f"<= {thresholds.max_cost_drag_pct:g}",
        ),
    ]


def promoted(gates: list[GateResult]) -> bool:
    """True only if every gate was evaluated and passed."""
    return all(gate.passed is True for gate in gates)


def verdict(gates: list[GateResult]) -> str:
    """One-line outcome for reports."""
    if promoted(gates):
        return "PASSED all gates: eligible for the next validation stage (not a profit claim)"
    failed = sum(gate.passed is False for gate in gates)
    missing = sum(gate.passed is None for gate in gates)
    return f"FLAGGED, not promoted: {failed} gate(s) failed, {missing} not run"
