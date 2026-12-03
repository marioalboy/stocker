"""Interface que o motor usa para falar com a corretora."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

import pandas as pd


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


class BrokerError(RuntimeError):
    pass


class LiveTradingBlocked(BrokerError):
    """Tentativa de operar em conta real sem liberação explícita."""


@dataclass(frozen=True)
class AccountInfo:
    login: int
    server: str
    is_demo: bool
    balance: float
    equity: float
    currency: str = "BRL"


@dataclass(frozen=True)
class SymbolSpec:
    symbol: str
    tick_size: float
    volume_min: float
    volume_step: float
    volume_max: float

    def round_price(self, price: float) -> float:
        ticks = round(price / self.tick_size)
        # round() de novo limpa resíduo de ponto flutuante (ex.: 0.30000000000000004)
        return round(ticks * self.tick_size, 8)

    def round_volume(self, volume: float) -> float:
        steps = int(volume / self.volume_step + 1e-9)
        return round(steps * self.volume_step, 8)


@dataclass(frozen=True)
class OrderResult:
    order_id: int
    price: float
    volume: float
    comment: str = ""


@dataclass(frozen=True)
class Deal:
    """Negócio executado (histórico da conta)."""

    time: pd.Timestamp  # horário do servidor
    symbol: str
    side: Side
    volume: float
    price: float
    is_exit: bool  # fecha (ou reduz) posição
    by_stop: bool = False  # executado pelo stop (sl) da posição


@dataclass(frozen=True)
class OpenPosition:
    """Posição aberta como a corretora a mostra (uma por ticket)."""

    symbol: str
    side: Side
    volume: float
    price_open: float
    price_current: float
    sl: float | None  # None = sem stop na corretora
    tp: float | None
    profit: float  # resultado aberto na moeda da conta, calculado pela corretora
    opened_at: pd.Timestamp  # horário do servidor
    ticket: int = 0


class Broker(ABC):
    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def shutdown(self) -> None: ...

    @abstractmethod
    def account(self) -> AccountInfo: ...

    @abstractmethod
    def symbol_spec(self, symbol: str) -> SymbolSpec: ...

    @abstractmethod
    def closed_bars(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame:
        """Últimas `count` barras FECHADAS (sem a barra em formação)."""

    def recent_bars(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame:
        """Últimas `count` barras, incluindo a mais recente, esteja ela fechada ou não. Para
        quem filtra por data: antes do pregão, a última barra D1 é a de ontem, já fechada, e
        `closed_bars` a pularia."""
        return self.closed_bars(symbol, timeframe, count)

    @abstractmethod
    def last_price(self, symbol: str, side: Side) -> float:
        """Preço de execução estimado: ask para compra, bid para venda."""

    @abstractmethod
    def position(self, symbol: str) -> float:
        """Posição líquida: positiva comprada, negativa vendida."""

    def open_positions(self) -> dict[str, float]:
        """Posição líquida de cada ativo com posição aberta na conta."""
        raise NotImplementedError

    def position_details(self) -> list[OpenPosition]:
        """Posições abertas na conta com entrada, cotação atual, stop e alvo."""
        raise NotImplementedError

    def deals(self, symbol: str, since: pd.Timestamp) -> list[Deal]:
        """Negócios do ativo a partir de `since` (horário do servidor), em ordem."""
        raise NotImplementedError

    @abstractmethod
    def market_order(
        self,
        symbol: str,
        side: Side,
        volume: float,
        sl: float | None = None,
        tp: float | None = None,
        comment: str = "",
    ) -> OrderResult: ...
