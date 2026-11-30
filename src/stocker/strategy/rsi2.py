from __future__ import annotations

import numpy as np
import pandas as pd

from .. import indicators as ind
from .base import Strategy


class Rsi2Dip(Strategy):
    """IFR(2): compra em queda forte dentro de tendência de alta (ações, diário).

    Só compra (sem venda a descoberto). Feita para carregar posição de um dia para o
    outro: configure o ativo com `day_trade: false`.

    - Entrada: IFR(`period`) abaixo de `entry_level` e, se `trend_period` > 0, fechamento
      acima da média simples de `trend_period` dias.
    - Saída (a primeira que ocorrer):
      fechamento acima da máxima das `exit_highs` barras anteriores;
      IFR acima de `exit_level` (se informado);
      `max_bars` barras em posição (saída por tempo).
    """

    def __init__(
        self,
        period: int = 2,
        entry_level: float = 10.0,
        exit_level: float | None = None,
        exit_highs: int = 2,
        trend_period: int = 200,
        max_bars: int = 7,
    ):
        if period < 1 or exit_highs < 1 or max_bars < 1 or trend_period < 0:
            raise ValueError("rsi2: parâmetros inválidos")
        self.period = period
        self.entry_level = entry_level
        self.exit_level = exit_level
        self.exit_highs = exit_highs
        self.trend_period = trend_period
        self.max_bars = max_bars
        self.warmup = max(trend_period, period + 1, exit_highs + 1)

    def target_series(self, bars: pd.DataFrame) -> pd.Series:
        close = bars["close"]
        rsi = ind.rsi(close, self.period).to_numpy(float)
        prev_high = bars["high"].rolling(self.exit_highs).max().shift(1).to_numpy(float)
        if self.trend_period:
            uptrend = (close > ind.sma(close, self.trend_period)).to_numpy()
        else:
            uptrend = np.ones(len(bars), dtype=bool)
        c = close.to_numpy(float)

        out = np.zeros(len(bars), dtype=int)
        pos = held = 0
        for i in range(len(bars)):
            if np.isnan(rsi[i]):
                continue
            if pos:
                held += 1
                if (
                    c[i] > prev_high[i]
                    or (self.exit_level is not None and rsi[i] > self.exit_level)
                    or held >= self.max_bars
                ):
                    pos = 0
            elif rsi[i] < self.entry_level and uptrend[i]:
                pos, held = 1, 0
            out[i] = pos
        return pd.Series(out, index=bars.index)

    def target_position(self, bars: pd.DataFrame) -> int:
        return int(self.target_series(bars).iloc[-1]) if len(bars) else 0
