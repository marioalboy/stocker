"""Regras de risco que valem acima de qualquer estratégia."""

from __future__ import annotations

import logging
from datetime import date, datetime

from .config import RiskConfig, SessionConfig

log = logging.getLogger(__name__)


class RiskManager:
    def __init__(self, risk: RiskConfig, session: SessionConfig):
        self.risk = risk
        self.session = session
        self.day: date | None = None
        self.start_equity: float | None = None
        self.trades_today = 0
        self.halted_reason: str | None = None

    def start_day(self, day: date, equity: float) -> None:
        self.day = day
        self.start_equity = equity
        self.trades_today = 0
        self.halted_reason = None
        log.info("novo dia %s, patrimônio inicial %.2f", day, equity)

    def update_equity(self, equity: float) -> None:
        """Para o dia se a perda desde a abertura passou do limite."""
        if self.halted_reason or self.start_equity is None:
            return
        loss = self.start_equity - equity
        if loss >= self.risk.max_daily_loss:
            self.halted_reason = (
                f"perda diária {loss:.2f} atingiu o limite {self.risk.max_daily_loss:.2f}"
            )
            log.warning("robô parado no dia: %s", self.halted_reason)

    @property
    def halted(self) -> bool:
        return self.halted_reason is not None

    def is_flatten_time(self, now: datetime) -> bool:
        """Hora de zerar as posições de day trade."""
        return now.time() >= self.session.flatten_at

    def entry_block_reason(self, now: datetime) -> str | None:
        """Motivo para não abrir/aumentar posição agora, ou None se pode."""
        if self.halted:
            return self.halted_reason
        if now.time() < self.session.start:
            return "antes do horário de início"
        if now.time() >= self.session.stop_new_entries:
            return "depois do horário limite de entradas"
        if self.trades_today >= self.risk.max_trades_per_day:
            return f"limite de {self.risk.max_trades_per_day} operações no dia"
        return None

    def register_entry(self) -> None:
        self.trades_today += 1
