"""Typed configuration loaded from YAML.

Secrets are never read from YAML: the config only names the environment variables
that hold them, and :mod:`trading_bot.execution.live_guard` reads those at start-up.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from datetime import date, time
from pathlib import Path
from typing import Any, TypeVar

import yaml

from trading_bot.instruments.sessions import AlwaysOpenCalendar, SessionCalendar, WeeklySessionCalendar
from trading_bot.instruments.specs import ALWAYS_OPEN_SESSION, TAX_REGIMES, ContractSpec

T = TypeVar("T")

MODES = ("paper", "live")
MAX_RISK_PER_TRADE_CEILING_PCT = 2.0
SECRET_KEY_HINTS = ("api_key", "api_secret", "secret", "password", "access_token")


class ConfigError(ValueError):
    """Raised when the configuration is missing, malformed or unsafe."""


@dataclass(frozen=True)
class LiveTradingConfig:
    """Live-trading gate. Disabled by default; keys are referenced by env-var name only."""

    enabled: bool = False
    exchange: str = "coindcx"
    api_key_env: str = "COINDCX_API_KEY"
    api_secret_env: str = "COINDCX_API_SECRET"


@dataclass(frozen=True)
class AccountConfig:
    """Simulated account. Equity is denominated in the quote currency of the traded symbols."""

    starting_equity: float = 1_000_000.0


@dataclass(frozen=True)
class DataConfig:
    """Market-data source and cache location."""

    cache_dir: str = "data/cache"
    exchange: str = "coindcx"
    timeframe: str = "1h"


@dataclass(frozen=True)
class DrawdownStep:
    """From ``drawdown_pct`` below peak equity, new-trade risk is scaled by ``risk_multiplier``."""

    drawdown_pct: float
    risk_multiplier: float


@dataclass(frozen=True)
class RiskConfig:
    """Risk limits. Percentages are percent of equity; a limit of 0 disables that check.

    Defaults follow ``docs/research/risk-architecture-chatgpt.md`` section 6 (conservative
    settings for an unproven system).
    """

    risk_per_trade_pct: float = 0.5
    max_risk_per_trade_pct: float = 1.0
    max_concurrent_positions: int = 3
    max_daily_loss_pct: float = 2.0
    max_weekly_loss_pct: float = 4.0
    max_drawdown_pct: float = 10.0
    stop_new_trades_drawdown_pct: float = 7.5
    drawdown_response: tuple[DrawdownStep, ...] = (DrawdownStep(3.0, 0.5), DrawdownStep(5.0, 0.25))
    max_aggregate_open_risk_pct: float = 1.5
    max_cluster_risk_pct: float = 1.0
    max_trades_per_day: int = 5
    max_trades_per_instrument_per_day: int = 2
    min_minutes_between_trades: float = 30.0
    cooldown_consecutive_losses: int = 3
    cooldown_minutes: float = 120.0
    min_reward_to_risk: float = 1.5
    include_costs_in_risk: bool = True
    kelly_fraction: float = 0.25
    kelly_min_trades: int = 30
    max_leverage: float = 1.0
    flatten_on_halt: bool = True
    kill_switch_file: str = "KILL_SWITCH"
    timezone: str = "Asia/Kolkata"


@dataclass(frozen=True)
class BacktestConfig:
    """Fill-cost model shared by the backtester and the paper engine."""

    fee_bps: float = 10.0
    slippage_bps: float = 5.0
    gst_pct_on_fees: float = 18.0
    cost_multiplier: float = 1.0
    stress_slippage_mult: float = 5.0
    stress_range_ratio: float = 2.0
    history_window: int = 1500
    tds_reduces_equity: bool = True
    vda_tax_rate_pct: float = 31.2


@dataclass(frozen=True)
class ValidationConfig:
    """Promotion gates applied to every report (``docs/research`` strategy and methodology packs).

    A strategy that fails or has not run any gate is flagged and must not be promoted
    to paper or live trading.
    """

    min_dsr: float = 0.95
    max_pbo: float = 0.20
    min_wfe: float = 0.50
    min_oos_sharpe: float = 0.7
    max_drawdown_pct: float = 20.0
    min_trades: int = 150
    min_t_stat: float = 3.0
    min_post_tax_profit_factor: float = 1.25
    max_cost_drag_pct: float = 40.0
    min_positive_neighbour_share: float = 0.5
    pbo_blocks: int = 8
    trial_log: str = "reports/trial_log.csv"


@dataclass(frozen=True)
class PaperConfig:
    """Paper-trading loop settings for the live public-data feed."""

    poll_seconds: float = 30.0
    warmup_candles: int = 300


@dataclass(frozen=True)
class LoggingConfig:
    """Console + rotating-file logging."""

    level: str = "INFO"
    file: str = "logs/trading_bot.log"
    max_bytes: int = 5_000_000
    backup_count: int = 5


@dataclass(frozen=True)
class Config:
    """Fully validated application configuration."""

    mode: str = "paper"
    live_trading: LiveTradingConfig = field(default_factory=LiveTradingConfig)
    account: AccountConfig = field(default_factory=AccountConfig)
    data: DataConfig = field(default_factory=DataConfig)
    strategy: str = "ema_trend"
    strategies: dict[str, dict[str, Any]] = field(default_factory=dict)
    risk: RiskConfig = field(default_factory=RiskConfig)
    backtest: BacktestConfig = field(default_factory=BacktestConfig)
    paper: PaperConfig = field(default_factory=PaperConfig)
    validation: ValidationConfig = field(default_factory=ValidationConfig)
    sweeps: dict[str, dict[str, list[Any]]] = field(default_factory=dict)
    records_dir: str = "records"
    reports_dir: str = "reports"
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    sessions: dict[str, SessionCalendar] = field(default_factory=dict)
    instruments: dict[str, ContractSpec] = field(default_factory=dict)

    def spec(self, symbol: str) -> ContractSpec:
        """Return the contract spec for ``symbol`` or raise :class:`ConfigError`."""
        try:
            return self.instruments[symbol]
        except KeyError as exc:
            known = ", ".join(sorted(self.instruments))
            raise ConfigError(f"No contract spec for '{symbol}'. Configured instruments: {known}") from exc

    def calendar(self, symbol: str) -> SessionCalendar:
        """Return the session calendar governing ``symbol``."""
        return self.sessions[self.spec(symbol).session]


def default_config_path() -> Path:
    """Locate ``config/default.yaml`` relative to the working directory or the repo root."""
    candidates = [Path("config/default.yaml"), Path(__file__).resolve().parents[3] / "config" / "default.yaml"]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ConfigError("config/default.yaml not found; pass --config explicitly")


def load_config(path: str | Path | None = None) -> Config:
    """Load and validate a YAML config file (defaults to ``config/default.yaml``)."""
    config_path = Path(path) if path is not None else default_config_path()
    if not config_path.is_file():
        raise ConfigError(f"Config file not found: {config_path}")
    with config_path.open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    if not isinstance(raw, dict):
        raise ConfigError(f"{config_path}: top level must be a mapping")
    return parse_config(raw)


def parse_config(raw: dict[str, Any]) -> Config:
    """Build a validated :class:`Config` from an already-parsed mapping."""
    _reject_inline_secrets(raw)
    sessions = _parse_sessions(_section(raw, "sessions"))
    config = Config(
        mode=str(raw.get("mode", "paper")),
        live_trading=_build(LiveTradingConfig, _section(raw, "live_trading"), "live_trading"),
        account=_build(AccountConfig, _section(raw, "account"), "account"),
        data=_build(DataConfig, _section(raw, "data"), "data"),
        strategy=str(raw.get("strategy", "ema_trend")),
        strategies={name: dict(params or {}) for name, params in _section(raw, "strategies").items()},
        risk=_parse_risk(_section(raw, "risk")),
        backtest=_build(BacktestConfig, _section(raw, "backtest"), "backtest"),
        paper=_build(PaperConfig, _section(raw, "paper"), "paper"),
        validation=_build(ValidationConfig, _section(raw, "validation"), "validation"),
        sweeps=_parse_sweeps(_section(raw, "sweeps")),
        records_dir=str(_section(raw, "records").get("output_dir", "records")),
        reports_dir=str(_section(raw, "reporting").get("output_dir", "reports")),
        logging=_build(LoggingConfig, _section(raw, "logging"), "logging"),
        sessions=sessions,
        instruments=_parse_instruments(_section(raw, "instruments"), sessions),
    )
    _validate(config)
    return config


def _section(raw: dict[str, Any], name: str) -> dict[str, Any]:
    value = raw.get(name) or {}
    if not isinstance(value, dict):
        raise ConfigError(f"'{name}' must be a mapping")
    return value


def _build(cls: type[T], values: dict[str, Any], section: str) -> T:
    """Instantiate dataclass ``cls`` from ``values``, rejecting unknown keys."""
    known = {f.name for f in dataclasses.fields(cls)}  # type: ignore[arg-type]
    unknown = set(values) - known
    if unknown:
        raise ConfigError(f"Unknown key(s) in '{section}': {', '.join(sorted(unknown))}")
    try:
        return cls(**values)
    except TypeError as exc:
        raise ConfigError(f"Invalid '{section}' section: {exc}") from exc


def _parse_risk(raw: dict[str, Any]) -> RiskConfig:
    values = dict(raw)
    if "drawdown_response" in values:
        steps = values["drawdown_response"] or []
        try:
            values["drawdown_response"] = tuple(
                sorted((DrawdownStep(**step) for step in steps), key=lambda step: step.drawdown_pct)
            )
        except TypeError as exc:
            raise ConfigError(f"risk.drawdown_response: {exc}") from exc
    return _build(RiskConfig, values, "risk")


def _parse_sweeps(raw: dict[str, Any]) -> dict[str, dict[str, list[Any]]]:
    sweeps: dict[str, dict[str, list[Any]]] = {}
    for strategy, grid in raw.items():
        if not isinstance(grid, dict) or not all(isinstance(values, list) and values for values in grid.values()):
            raise ConfigError(f"sweeps.{strategy} must map parameter names to non-empty lists")
        sweeps[strategy] = {str(name): list(values) for name, values in grid.items()}
    return sweeps


def _reject_inline_secrets(node: Any, path: str = "") -> None:
    """Refuse configs that embed credentials instead of naming environment variables."""
    if isinstance(node, dict):
        for key, value in node.items():
            key_text = str(key).lower()
            here = f"{path}.{key}" if path else str(key)
            is_secret_key = any(hint in key_text for hint in SECRET_KEY_HINTS) and not key_text.endswith("_env")
            if is_secret_key and value not in (None, ""):
                raise ConfigError(
                    f"'{here}' looks like an inline secret. Put secrets in environment variables "
                    "and reference them by name (e.g. api_key_env)."
                )
            _reject_inline_secrets(value, here)


def _parse_time(value: Any, where: str) -> time:
    try:
        hours, minutes = str(value).split(":")
        return time(int(hours), int(minutes))
    except ValueError as exc:
        raise ConfigError(f"{where}: expected HH:MM, got {value!r}") from exc


def _parse_sessions(raw: dict[str, Any]) -> dict[str, SessionCalendar]:
    sessions: dict[str, SessionCalendar] = {ALWAYS_OPEN_SESSION: AlwaysOpenCalendar()}
    for name, body in raw.items():
        if not isinstance(body, dict):
            raise ConfigError(f"sessions.{name} must be a mapping")
        try:
            holidays = frozenset(date.fromisoformat(str(day)) for day in body.get("holidays") or [])
        except ValueError as exc:
            raise ConfigError(f"sessions.{name}.holidays: {exc}") from exc
        sessions[name] = WeeklySessionCalendar(
            timezone=str(body.get("timezone", "Asia/Kolkata")),
            open_time=_parse_time(body.get("open", "00:00"), f"sessions.{name}.open"),
            close_time=_parse_time(body.get("close", "23:59"), f"sessions.{name}.close"),
            weekdays=frozenset(int(day) for day in body.get("weekdays", [0, 1, 2, 3, 4])),
            holidays=holidays,
        )
    return sessions


def _parse_instruments(raw: dict[str, Any], sessions: dict[str, SessionCalendar]) -> dict[str, ContractSpec]:
    instruments: dict[str, ContractSpec] = {}
    for symbol, body in raw.items():
        if not isinstance(body, dict):
            raise ConfigError(f"instruments.{symbol} must be a mapping")
        spec = _build(ContractSpec, {"symbol": symbol, **body}, f"instruments.{symbol}")
        if spec.session not in sessions:
            raise ConfigError(f"instruments.{symbol}.session '{spec.session}' is not defined under 'sessions'")
        for attr in ("tick_size", "qty_step", "min_qty", "contract_multiplier"):
            if getattr(spec, attr) <= 0:
                raise ConfigError(f"instruments.{symbol}.{attr} must be > 0")
        if spec.tds_bps < 0:
            raise ConfigError(f"instruments.{symbol}.tds_bps must be >= 0")
        if spec.tax_regime not in TAX_REGIMES:
            raise ConfigError(f"instruments.{symbol}.tax_regime must be one of {TAX_REGIMES}")
        if spec.funding_interval_hours < 0:
            raise ConfigError(f"instruments.{symbol}.funding_interval_hours must be >= 0")
        instruments[symbol] = spec
    return instruments


def _validate(config: Config) -> None:
    if config.mode not in MODES:
        raise ConfigError(f"mode must be one of {MODES}, got '{config.mode}'")
    if config.mode == "live" and not config.live_trading.enabled:
        raise ConfigError("mode=live requires live_trading.enabled=true")
    if config.account.starting_equity <= 0:
        raise ConfigError("account.starting_equity must be > 0")
    risk = config.risk
    if not 0 < risk.risk_per_trade_pct <= risk.max_risk_per_trade_pct:
        raise ConfigError("risk: need 0 < risk_per_trade_pct <= max_risk_per_trade_pct")
    if risk.max_risk_per_trade_pct > MAX_RISK_PER_TRADE_CEILING_PCT:
        raise ConfigError(f"risk.max_risk_per_trade_pct above {MAX_RISK_PER_TRADE_CEILING_PCT:g}% is refused")
    if risk.max_concurrent_positions < 1:
        raise ConfigError("risk.max_concurrent_positions must be >= 1")
    for name in ("max_daily_loss_pct", "max_drawdown_pct"):
        if not 0 < getattr(risk, name) < 100:
            raise ConfigError(f"risk.{name} must be between 0 and 100")
    for name in (
        "max_weekly_loss_pct",
        "stop_new_trades_drawdown_pct",
        "max_aggregate_open_risk_pct",
        "max_cluster_risk_pct",
        "max_trades_per_day",
        "max_trades_per_instrument_per_day",
        "min_minutes_between_trades",
        "cooldown_consecutive_losses",
        "cooldown_minutes",
        "min_reward_to_risk",
        "kelly_min_trades",
    ):
        if getattr(risk, name) < 0:
            raise ConfigError(f"risk.{name} must be >= 0")
    if not 0 <= risk.kelly_fraction <= 0.5:
        raise ConfigError("risk.kelly_fraction must be between 0 (disabled) and 0.5 (half Kelly)")
    if any(not 0 < step.risk_multiplier <= 1 or step.drawdown_pct <= 0 for step in risk.drawdown_response):
        raise ConfigError("risk.drawdown_response: need drawdown_pct > 0 and 0 < risk_multiplier <= 1")
    if risk.max_leverage <= 0:
        raise ConfigError("risk.max_leverage must be > 0")
    backtest = config.backtest
    if backtest.fee_bps < 0 or backtest.slippage_bps < 0:
        raise ConfigError("backtest.fee_bps and backtest.slippage_bps must be >= 0")
    if backtest.cost_multiplier < 1 or backtest.stress_slippage_mult < 1 or backtest.gst_pct_on_fees < 0:
        raise ConfigError("backtest: cost_multiplier and stress_slippage_mult must be >= 1, gst_pct_on_fees >= 0")
    if config.validation.pbo_blocks < 2 or config.validation.pbo_blocks % 2:
        raise ConfigError("validation.pbo_blocks must be an even number >= 2")
    unknown_sweeps = set(config.sweeps) - set(config.strategies)
    if unknown_sweeps:
        raise ConfigError(f"sweeps defined for unconfigured strategies: {', '.join(sorted(unknown_sweeps))}")
    if config.backtest.history_window < 2:
        raise ConfigError("backtest.history_window must be >= 2")
    if config.strategy not in config.strategies:
        raise ConfigError(f"strategy '{config.strategy}' has no entry under 'strategies'")
