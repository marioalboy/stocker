"""Carrega e valida a configuração do robô (YAML)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import time
from pathlib import Path
from typing import Any

import yaml

LIVE_CONFIRM_ENV = "STOCKER_LIVE_CONFIRM"
LIVE_CONFIRM_VALUE = "EU_ACEITO_O_RISCO"
PASSWORD_ENV = "STOCKER_MT5_PASSWORD"


@dataclass(frozen=True)
class MT5Config:
    terminal_path: str | None = None
    login: int | None = None
    server: str | None = None
    magic: int = 260001
    deviation: int = 10

    @property
    def password(self) -> str | None:
        return os.environ.get(PASSWORD_ENV)


@dataclass(frozen=True)
class SessionConfig:
    timezone: str = "America/Sao_Paulo"
    start: time = time(9, 15)
    stop_new_entries: time = time(17, 0)
    flatten_at: time = time(17, 45)


@dataclass(frozen=True)
class RiskConfig:
    max_daily_loss: float = 300.0
    max_trades_per_day: int = 10


@dataclass(frozen=True)
class InstrumentConfig:
    symbol: str
    timeframe: str = "M5"
    volume: float = 1
    max_volume: float = 1
    point_value: float = 1.0
    stop_distance: float | None = None
    take_distance: float | None = None
    allow_short: bool = True
    # True: zera no horário de zeragem. False: pode dormir posicionado (swing).
    day_trade: bool = True
    strategy: dict[str, Any] = field(default_factory=lambda: {"name": "ma_cross"})


@dataclass(frozen=True)
class Config:
    allow_live: bool = False
    dry_run: bool = True
    mt5: MT5Config = field(default_factory=MT5Config)
    session: SessionConfig = field(default_factory=SessionConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    instruments: tuple[InstrumentConfig, ...] = ()

    @property
    def live_unlocked(self) -> bool:
        """Conta real só é liberada com a flag no YAML E a confirmação no ambiente."""
        return self.allow_live and os.environ.get(LIVE_CONFIRM_ENV) == LIVE_CONFIRM_VALUE


def _parse_time(value: Any, name: str) -> time:
    if isinstance(value, time):
        return value
    try:
        hh, mm = str(value).split(":")
        return time(int(hh), int(mm))
    except ValueError as exc:
        raise ValueError(f"session.{name}: horário inválido {value!r} (use HH:MM)") from exc


def parse_config(raw: dict[str, Any]) -> Config:
    raw = raw or {}
    session_raw = raw.get("session") or {}
    session = SessionConfig(
        timezone=session_raw.get("timezone", SessionConfig.timezone),
        **{
            key: _parse_time(session_raw[key], key)
            for key in ("start", "stop_new_entries", "flatten_at")
            if key in session_raw
        },
    )
    if not session.start < session.stop_new_entries <= session.flatten_at:
        raise ValueError("session: é preciso start < stop_new_entries <= flatten_at")

    instruments = []
    for item in raw.get("instruments") or []:
        inst = InstrumentConfig(**item)
        if inst.volume <= 0 or inst.volume > inst.max_volume:
            raise ValueError(f"{inst.symbol}: volume precisa estar entre 0 e max_volume")
        instruments.append(inst)
    if not instruments:
        raise ValueError("instruments: configure pelo menos um ativo")

    return Config(
        allow_live=bool(raw.get("allow_live", False)),
        dry_run=bool(raw.get("dry_run", True)),
        mt5=MT5Config(**(raw.get("mt5") or {})),
        session=session,
        risk=RiskConfig(**(raw.get("risk") or {})),
        instruments=tuple(instruments),
    )


def load_config(path: str | Path) -> Config:
    with open(path, encoding="utf-8") as fh:
        return parse_config(yaml.safe_load(fh))
