from __future__ import annotations

import numpy as np
import pandas as pd

from .. import indicators as ind
from ._util import day_starts
from .base import Strategy


class AdxTrend(Strategy):
    """Tendência com ADX e stop móvel por ATR (WIN e ações, 15 min).

    - Sinal de entrada: com ADX >= `adx_min`, o +DI cruza acima do -DI (compra) ou o
      -DI cruza acima do +DI (venda); também vale o ADX cruzar `adx_min` para cima com
      um DI já dominante.
    - Stop móvel no fechamento: maior fechamento desde a entrada menos `atr_mult` ATRs
      (no espelho para a venda). Nunca recua.
    - Sinal contrário vira a mão.
    - `intraday=True` recomeça a cada dia sem posição (para day trade).
    """

    def __init__(
        self,
        adx_period: int = 14,
        adx_min: float = 25.0,
        atr_period: int = 14,
        atr_mult: float = 3.0,
        intraday: bool = True,
    ):
        if adx_period < 2 or atr_period < 2 or atr_mult <= 0:
            raise ValueError("adx_trend: parâmetros inválidos")
        self.adx_period = adx_period
        self.adx_min = adx_min
        self.atr_period = atr_period
        self.atr_mult = atr_mult
        self.intraday = intraday
        # o ADX é suavizado duas vezes: precisa de ~2 períodos para estabilizar
        self.warmup = 2 * max(adx_period, atr_period) + 1

    def entry_signals(self, bars: pd.DataFrame) -> pd.Series:
        """+1/-1 nas barras com sinal de entrada, 0 nas demais."""
        a = ind.adx(bars, self.adx_period)
        plus, minus, adx = a["plus_di"], a["minus_di"], a["adx"]
        strong = adx >= self.adx_min
        bull, bear = plus > minus, minus > plus
        bull_cross = bull & ~bull.shift(1, fill_value=False)
        bear_cross = bear & ~bear.shift(1, fill_value=False)
        strong_start = strong & ~strong.shift(1, fill_value=False)
        long_ = strong & (bull_cross | (strong_start & bull))
        short = strong & (bear_cross | (strong_start & bear))
        return long_.astype(int) - short.astype(int)

    def target_series(self, bars: pd.DataFrame) -> pd.Series:
        signal = self.entry_signals(bars).to_numpy()
        close = bars["close"].to_numpy(float)
        atr = ind.atr(bars, self.atr_period).to_numpy(float)
        new_day = day_starts(bars.index)

        out = np.zeros(len(bars), dtype=int)
        pos = 0
        stop = np.nan
        for i in range(len(bars)):
            if self.intraday and new_day[i]:
                pos = 0
            if np.isnan(atr[i]):
                continue
            if pos != 0:
                trail = close[i] - pos * self.atr_mult * atr[i]
                stop = max(stop, trail) if pos > 0 else min(stop, trail)
                if (close[i] <= stop if pos > 0 else close[i] >= stop):
                    pos = 0
            if signal[i] != 0 and signal[i] != pos:
                pos = int(signal[i])
                stop = close[i] - pos * self.atr_mult * atr[i]
            out[i] = pos
        return pd.Series(out, index=bars.index)

    def describe(self, bars: pd.DataFrame) -> dict[str, float]:
        a = ind.adx(bars, self.adx_period).iloc[-1]
        return {
            "adx": float(a["adx"]),
            "+di": float(a["plus_di"]),
            "-di": float(a["minus_di"]),
            "atr": float(ind.atr(bars, self.atr_period).iloc[-1]),
        }

    def target_position(self, bars: pd.DataFrame) -> int:
        return int(self.target_series(bars).iloc[-1]) if len(bars) else 0
