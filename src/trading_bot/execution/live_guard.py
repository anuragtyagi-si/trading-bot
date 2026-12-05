"""Start-up guard for live trading.

Live trading needs BOTH an explicit config flag and credentials supplied through
environment variables. Passing the guard still does not place orders: no adapter in this
scaffold implements order placement.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from trading_bot.config.loader import Config


class LiveTradingRefused(RuntimeError):
    """Raised when live trading is requested without satisfying every precondition."""


def assert_live_trading_allowed(config: Config, env: Mapping[str, str] | None = None) -> None:
    """Raise :class:`LiveTradingRefused` unless live trading is explicitly enabled and keyed.

    Requires ``mode: live``, ``live_trading.enabled: true`` and non-empty values in the
    environment variables named by ``live_trading.api_key_env`` / ``api_secret_env``.
    """
    environment = os.environ if env is None else env
    live = config.live_trading
    if config.mode != "live" or not live.enabled:
        raise LiveTradingRefused(
            "Live trading is disabled. It requires mode: live AND live_trading.enabled: true in the "
            "config; the default is paper trading."
        )
    missing = [name for name in (live.api_key_env, live.api_secret_env) if not environment.get(name, "").strip()]
    if missing:
        raise LiveTradingRefused(
            f"Live trading refused: environment variable(s) {', '.join(missing)} are not set. "
            "Keys are read from the environment only and must be trade-only (no withdrawal permission)."
        )
