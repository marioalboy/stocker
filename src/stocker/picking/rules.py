"""Regras do stock picking (versão 2, de 01/12/2026: ranking por pontuação).

0. Universo: ações da carteira do dia do Ibovespa, uma por empresa.
1. Antes da abertura, o Claude classifica as notícias de cada ação (positiva / negativa /
   neutra, relevância alta / media / baixa). Proventos, OPA e recomendações de analistas
   não contam como notícia positiva relevante.
2. Faixa de abertura: máxima e mínima dos primeiros 15 minutos (10:00-10:15).
3. A partir das 10:30, a cada barra M5 fechada até 12:00, o robô avalia TODAS as ações:
   - elimina: fora da tendência (fechamento de ontem abaixo da MM50 diária ou MM50
     caindo em 10 pregões), notícia negativa, preço na faixa ou abaixo dela, stop (mínima
     da faixa) a mais de 3% do preço;
   - pontua (máximo 11): força relativa (retorno de 60 pregões acima do BOVA11) 3;
     espaço até a resistência (máxima de 120 pregões) de pelo menos 2x o risco, ou
     topo, 1; volume da faixa >= 1,5x a mediana dos 20 pregões anteriores 1; preço acima
     da VWAP do dia 1; acima da abertura 1; gap de abertura entre -1% e +3% 1; perto da
     máxima do dia (terço superior) 1; notícia positiva: relevância media 1, alta 2.
4. Compra as de pontuação >= mínimo (padrão 8), da maior para a menor (empate: maior
   força relativa), enquanto houver capital. Não atingiu: não compra.
5. Stop na mínima da faixa (ordem stop no servidor). Sem alvo.
6. Uma compra por ação no dia. Lotes de 100 até R$ 5 mil por ação (1 lote se a ação for
   cara e couber); abertas somadas <= R$ 10 mil; risco até o stop <= 2% do total por
   operação. Capital liberado por um stop volta a ficar disponível. Zera tudo às 16:30.
7. Parada do dia se a perda da conta passar de R$ 300.

Os pesos e o mínimo NÃO foram calibrados (escolha a priori, ver docs/picking); o diário
grava a avaliação de todas as ações a cada barra para calibrar com os dados da demo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

import pandas as pd

RELEVANCE_RANK = {"alta": 2, "media": 1, "baixa": 0}
SCORE_MAX = 11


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


@dataclass(frozen=True)
class DailyContext:
    """O que se sabe da ação antes do pregão (barras diárias e M5 dos dias anteriores)."""
    prev_close: float
    ma50: float
    ma50_before: float          # MM50 de 10 pregões antes
    ret60: float                # retorno dos últimos 60 pregões
    resistance: float           # máxima dos 120 pregões anteriores
    # volume típico da faixa de abertura: MEDIANA dos 20 pregões anteriores (a média era
    # puxada por dias atípicos, como leilões e blocos; desde 03/12/2026)
    or_volume_median: float | None


def daily_context(d1: pd.DataFrame, m5: pd.DataFrame, today: date, open_time: time,
                  minutes: int) -> DailyContext | None:
    """None se não há histórico diário suficiente (ação nova)."""
    d1 = d1[d1.index.normalize() < pd.Timestamp(today)]
    if len(d1) < 61:
        return None
    c = d1["close"]
    ma50 = c.rolling(50).mean()
    or_median = None
    if m5 is not None and not m5.empty:
        m5 = m5[m5.index.normalize() < pd.Timestamp(today)]
        mins = m5.index.hour * 60 + m5.index.minute
        start = open_time.hour * 60 + open_time.minute
        rng = m5[(mins >= start) & (mins < start + minutes)]
        per_day = rng["volume"].groupby(rng.index.normalize()).sum().tail(20)
        if len(per_day) >= 5:
            or_median = float(per_day.median())
    return DailyContext(prev_close=float(c.iloc[-1]), ma50=float(ma50.iloc[-1]),
                        ma50_before=float(ma50.iloc[-11]), ret60=float(c.iloc[-1] / c.iloc[-61] - 1),
                        resistance=float(d1["high"].tail(120).max()), or_volume_median=or_median)


@dataclass(frozen=True)
class Evaluation:
    price: float
    stop: float
    score: int = 0
    points: dict[str, int] = field(default_factory=dict)
    block: str | None = None    # motivo de eliminação (None: candidata)
    rs_margin: float = 0.0      # retorno de 60 pregões menos o do mercado (desempate)

    def describe(self) -> str:
        if self.block:
            return self.block
        return " ".join(f"{k}+{v}" for k, v in self.points.items() if v) or "nenhum ponto"


def evaluate(today: pd.DataFrame, orr: OpeningRange, ctx: DailyContext | None,
             market_ret60: float | None, sentiment: str, relevance: str,
             max_stop_pct: float = 0.03, min_relevance: str = "media") -> Evaluation:
    """Avalia a ação na última barra fechada de hoje (ver o docstring do módulo)."""
    price, stop = float(today["close"].iloc[-1]), float(orr.low)

    def blocked(reason):
        return Evaluation(price, stop, block=reason)

    if ctx is None:
        return blocked("sem histórico diário")
    if not (ctx.prev_close > ctx.ma50 and ctx.ma50 > ctx.ma50_before):
        return blocked("fora da tendência (MM50)")
    if sentiment == "negativa":
        return blocked("notícia negativa")
    if price <= orr.high:
        return blocked("na faixa de abertura ou abaixo")
    if (price - stop) / price > max_stop_pct:
        return blocked(f"stop a {(price - stop) / price:.1%} do preço")

    day_open = float(today["open"].iloc[0])
    hi, lo = float(today["high"].max()), float(today["low"].min())
    typical = (today["high"] + today["low"] + today["close"]) / 3
    vwap = float((typical * today["volume"]).sum() / today["volume"].sum()) \
        if today["volume"].sum() > 0 else price
    gap = day_open / ctx.prev_close - 1
    rs_margin = ctx.ret60 - market_ret60 if market_ret60 is not None else 0.0
    news = RELEVANCE_RANK.get(relevance, 0) if sentiment == "positiva" and \
        RELEVANCE_RANK.get(relevance, 0) >= RELEVANCE_RANK[min_relevance] else 0
    points = {
        "forca_relativa": 3 if market_ret60 is not None and rs_margin > 0 else 0,
        "espaco": 1 if price >= ctx.resistance
        or ctx.resistance - price >= 2 * (price - stop) else 0,
        "volume": 1 if ctx.or_volume_median and orr.volume >= 1.5 * ctx.or_volume_median else 0,
        "vwap": 1 if price > vwap else 0,
        "abertura": 1 if price > day_open else 0,
        "gap": 1 if -0.01 <= gap <= 0.03 else 0,
        "maxima": 1 if hi > lo and (price - lo) / (hi - lo) >= 2 / 3 else 0,
        "noticia": news,
    }
    return Evaluation(price, stop, sum(points.values()), points, None, rs_margin)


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


def cap_by_risk(qty: int, price: float, stop: float, lot: float, max_risk: float) -> int:
    """Reduz a quantidade (em lotes) até o risco até o stop caber em `max_risk` reais."""
    while qty > 0 and qty * (price - stop) > max_risk:
        qty -= int(lot)
    return max(qty, 0)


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
