from __future__ import annotations

import numpy as np
import pandas as pd

from .. import indicators as ind
from ._util import as_minutes, day_starts, minutes_of_day, parse_time
from .base import Strategy


class BollingerVwapReversion(Strategy):
    """Volta à média com Bollinger e VWAP do dia (feita para o WIN em 5 min).

    - Compra quando o fechamento fica abaixo da banda inferior E abaixo da VWAP do dia
      (preço esticado para baixo do "preço justo"); venda no espelho.
    - Sai quando o fechamento volta à média: a média de Bollinger (`exit_at="mid"`) ou
      a VWAP (`exit_at="vwap"`).
    - Stop no fechamento a `stop_atr` ATRs do preço de entrada e saída por tempo após
      `max_bars` barras.
    - Não entra nas `skip_first_bars` barras do dia (o gap da abertura distorce as bandas)
      nem depois de `entry_until`.
    """

    def __init__(
        self,
        period: int = 20,
        width: float = 2.0,
        use_vwap: bool = True,
        exit_at: str = "mid",
        stop_atr: float = 2.0,
        atr_period: int = 14,
        max_bars: int = 24,
        skip_first_bars: int = 3,
        entry_until: str = "16:30",
    ):
        if period < 2 or width <= 0 or stop_atr <= 0 or max_bars < 1:
            raise ValueError("bollinger_vwap: parâmetros inválidos")
        if exit_at not in ("mid", "vwap"):
            raise ValueError("bollinger_vwap: exit_at precisa ser 'mid' ou 'vwap'")
        self.period = period
        self.width = width
        self.use_vwap = use_vwap
        self.exit_at = exit_at
        self.stop_atr = stop_atr
        self.atr_period = atr_period
        self.max_bars = max_bars
        self.skip_first_bars = skip_first_bars
        self.entry_until = as_minutes(parse_time(entry_until))
        self.warmup = max(period, atr_period) + 1

    def target_series(self, bars: pd.DataFrame) -> pd.Series:
        close = bars["close"].to_numpy(float)
        bands = ind.bollinger(bars["close"], self.period, self.width)
        lower, upper, mid = (bands[c].to_numpy(float) for c in ("lower", "upper", "mid"))
        vwap = ind.session_vwap(bars).to_numpy(float)
        atr = ind.atr(bars, self.atr_period).to_numpy(float)
        exit_line = mid if self.exit_at == "mid" else vwap
        new_day = day_starts(bars.index)
        minute = minutes_of_day(bars.index)

        out = np.zeros(len(bars), dtype=int)
        pos = held = bar_of_day = 0
        stop = np.nan
        for i in range(len(bars)):
            if new_day[i]:
                pos, bar_of_day = 0, 0
            bar_of_day += 1
            if np.isnan(lower[i]) or np.isnan(atr[i]):
                continue
            if pos != 0:
                held += 1
                back_to_mean = close[i] >= exit_line[i] if pos > 0 else close[i] <= exit_line[i]
                stopped = close[i] <= stop if pos > 0 else close[i] >= stop
                if back_to_mean or stopped or held >= self.max_bars:
                    pos = 0
            elif bar_of_day > self.skip_first_bars and minute[i] < self.entry_until:
                below = close[i] < lower[i] and (not self.use_vwap or close[i] < vwap[i])
                above = close[i] > upper[i] and (not self.use_vwap or close[i] > vwap[i])
                if below or above:
                    pos = 1 if below else -1
                    held = 0
                    stop = close[i] - pos * self.stop_atr * atr[i]
            out[i] = pos
        return pd.Series(out, index=bars.index)

    def describe(self, bars: pd.DataFrame) -> dict[str, float]:
        b = ind.bollinger(bars["close"], self.period, self.width).iloc[-1]
        return {
            "inf": float(b["lower"]),
            "media": float(b["mid"]),
            "sup": float(b["upper"]),
            "vwap": float(ind.session_vwap(bars).iloc[-1]),
            "atr": float(ind.atr(bars, self.atr_period).iloc[-1]),
        }

    def target_position(self, bars: pd.DataFrame) -> int:
        return int(self.target_series(bars).iloc[-1]) if len(bars) else 0
