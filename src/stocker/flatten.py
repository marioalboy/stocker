"""Zeragem manual: fecha a mercado as posições abertas na conta."""

from __future__ import annotations

import time as time_mod
from dataclasses import dataclass

from .broker import Broker, BrokerError, Side


@dataclass(frozen=True)
class FlattenOutcome:
    symbol: str
    before: float
    after: float | None  # None = não deu para conferir
    order_id: int | None = None
    price: float | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.after == 0


def select_positions(broker: Broker, symbols: list[str] | None = None) -> dict[str, float]:
    """Posições abertas; com `symbols`, só as desses ativos."""
    positions = broker.open_positions()
    if symbols:
        wanted = set(symbols)
        positions = {s: v for s, v in positions.items() if s in wanted}
    return positions


def flatten_positions(
    broker: Broker, positions: dict[str, float], settle_seconds: float = 1.0
) -> list[FlattenOutcome]:
    """Envia a ordem contrária de cada posição e confere se zerou. Um ativo que falhar
    não impede a zeragem dos outros."""
    outcomes = []
    for symbol, net in positions.items():
        side = Side.SELL if net > 0 else Side.BUY
        try:
            volume = broker.symbol_spec(symbol).round_volume(abs(net))
            result = broker.market_order(symbol, side, volume, comment="stocker zeragem manual")
        except BrokerError as exc:
            outcomes.append(FlattenOutcome(symbol, net, None, error=str(exc)))
            continue
        if settle_seconds:
            time_mod.sleep(settle_seconds)
        try:
            after = broker.position(symbol)
        except BrokerError as exc:
            outcomes.append(FlattenOutcome(symbol, net, None, result.order_id, result.price,
                                           error=f"ordem enviada, mas a conferência falhou: {exc}"))
            continue
        outcomes.append(FlattenOutcome(symbol, net, after, result.order_id, result.price))
    return outcomes
