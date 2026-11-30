"""Regras fixas do stock picking (definidas antes do teste na demo; não otimizar no meio).

0. Universo: ações da carteira do dia do Ibovespa, uma por empresa.
1. Antes da abertura, o Claude classifica as notícias de cada ação (positiva / negativa /
   neutra, relevância alta / media / baixa).
2. Faixa de abertura: máxima e mínima dos primeiros 15 minutos (10:00-10:15, 3 barras M5).
3. Sinal: primeira barra M5 do dia que fecha acima da máxima da faixa E acima do
   fechamento do pregão anterior (tendência inicial de alta), começando até 12:00.
4. Compra só com notícia positiva de relevância media ou alta. Os demais sinais são só
   registrados, com o resultado simulado, para comparar no fim do teste.
5. Stop na mínima da faixa (ordem stop no servidor). Sem alvo. Não compra se o stop ficar
   a mais de 3% do preço.
6. Uma operação por ação no dia. Cada compra em lotes de 100 até R$ 5 mil; se um lote
   passa de R$ 5 mil, compra 1 lote (o MT5 da Clear não tem o fracionário). Quantas
   posições couberem, mas as abertas somadas nunca passam de R$ 10 mil (sem
   alavancagem): a última compra pode sair menor, com o que sobra. Zera tudo às 16:30.
7. Parada do dia se a perda passar de R$ 300.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta

import pandas as pd

RELEVANCE_RANK = {"alta": 2, "media": 1, "baixa": 0}


@dataclass(frozen=True)
class OpeningRange:
    high: float
    low: float
    open: float
    volume: float
    end: datetime  # início da primeira barra depois da faixa


def _at(day, clock: time) -> pd.Timestamp:
    return pd.Timestamp(datetime.combine(day, clock))


def opening_range(today: pd.DataFrame, open_time: time, minutes: int) -> OpeningRange | None:
    """Faixa dos primeiros `minutes` do pregão. None enquanto a faixa não terminou ou se a
    ação não negociou nela (leilão estendido, suspensão)."""
    if today.empty:
        return None
    start = _at(today.index[0].date(), open_time)
    end = start + timedelta(minutes=minutes)
    bars = today[(today.index >= start) & (today.index < end)]
    if bars.empty or today.index[-1] < end - timedelta(minutes=5):
        return None  # a última barra da faixa ainda não fechou
    return OpeningRange(float(bars["high"].max()), float(bars["low"].min()),
                        float(bars["open"].iloc[0]), float(bars["volume"].sum()), end)


def is_breakout(close: float, orr: OpeningRange, prev_close: float | None) -> bool:
    return close > orr.high and (prev_close is None or close > prev_close)


def lot_quantity(price: float, budget: float, lot: float) -> int:
    """Maior múltiplo do lote que cabe no orçamento (0 se nem um lote cabe)."""
    if price <= 0 or lot <= 0:
        return 0
    return int(budget // (price * lot) * lot)


def position_size(price: float, lot: float, budget: float, available: float) -> int:
    """Lotes até o orçamento da posição, sem passar do que sobra do total. Se nem um lote
    cabe no orçamento (ação cara), 1 lote, desde que caiba no que sobra."""
    qty = lot_quantity(price, min(budget, available), lot)
    if qty == 0 and price * lot <= available:
        qty = int(lot)
    return qty


def news_allows(sentiment: str, relevance: str, min_relevance: str) -> bool:
    return sentiment == "positiva" and RELEVANCE_RANK[relevance] >= RELEVANCE_RANK[min_relevance]


@dataclass(frozen=True)
class Exit:
    time: pd.Timestamp
    price: float
    reason: str


def simulate_trade(today: pd.DataFrame, signal_bar: pd.Timestamp, stop: float,
                   flatten_at: time) -> tuple[float, Exit] | None:
    """Entrada na abertura da barra seguinte ao sinal; saída no stop (na abertura, se a
    barra abrir abaixo dele) ou na zeragem. Mesmas convenções do backtest. None se ainda
    não há barra depois do sinal."""
    after = today[today.index > signal_bar]
    if after.empty:
        return None
    entry = float(after["open"].iloc[0])
    flat = _at(signal_bar.date(), flatten_at)
    for t, bar in after.iterrows():
        if t >= flat:
            return entry, Exit(t, float(bar["open"]), "zeragem")
        if bar["low"] <= stop:
            return entry, Exit(t, min(float(bar["open"]), stop), "stop")
    last = after.index[-1]
    reason = "zeragem" if last + timedelta(minutes=5) >= flat else "em aberto"
    return entry, Exit(last, float(after["close"].iloc[-1]), reason)
