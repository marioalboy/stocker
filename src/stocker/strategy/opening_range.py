from __future__ import annotations

import numpy as np
import pandas as pd

from ._util import as_minutes, day_starts, minutes_of_day, parse_time
from .base import Strategy


class OpeningRangeBreakout(Strategy):
    """Rompimento da faixa de abertura (feita para o WIN em 5 min).

    - A faixa é a máxima/mínima das barras que começam entre `session_open` e
      `session_open + range_minutes`.
    - Depois dela, fechamento acima da máxima compra; abaixo da mínima vende.
      Só entra até `entry_until` e no máximo uma vez por dia.
    - Stop no fechamento além do lado oposto da faixa (`stop="opposite"`) ou do meio
      dela (`stop="mid"`). Alvo opcional: `target_mult` vezes a largura da faixa.
    - Dias com faixa maior que `max_range` (em pontos) são ignorados.
    - A zeragem do fim do dia fica com o horário de zeragem da sessão.
    """

    def __init__(
        self,
        session_open: str = "09:00",
        range_minutes: int = 15,
        entry_until: str = "11:00",
        stop: str = "opposite",
        target_mult: float | None = None,
        max_range: float | None = None,
    ):
        if range_minutes <= 0:
            raise ValueError("opening_range: range_minutes precisa ser positivo")
        if stop not in ("opposite", "mid"):
            raise ValueError("opening_range: stop precisa ser 'opposite' ou 'mid'")
        self.open_min = as_minutes(parse_time(session_open))
        self.range_end = self.open_min + range_minutes
        self.entry_until = as_minutes(parse_time(entry_until))
        if self.entry_until <= self.range_end:
            raise ValueError("opening_range: entry_until precisa ser depois do fim da faixa")
        self.stop = stop
        self.target_mult = target_mult
        self.max_range = max_range
        # o motor busca 3x o warmup: cobre um pregão inteiro de M5
        self.warmup = 60

    def target_series(self, bars: pd.DataFrame) -> pd.Series:
        minute = minutes_of_day(bars.index)
        new_day = day_starts(bars.index)
        high, low, close = (bars[c].to_numpy(float) for c in ("high", "low", "close"))
        out = np.zeros(len(bars), dtype=int)

        pos = 0
        traded = False
        r_high = r_low = np.nan
        stop = target = np.nan
        for i in range(len(bars)):
            if new_day[i]:
                pos, traded = 0, False
                r_high = r_low = np.nan
            m = minute[i]
            if self.open_min <= m < self.range_end:
                r_high = high[i] if np.isnan(r_high) else max(r_high, high[i])
                r_low = low[i] if np.isnan(r_low) else min(r_low, low[i])
                out[i] = 0
                continue

            if pos != 0:
                hit_stop = close[i] < stop if pos > 0 else close[i] > stop
                hit_target = not np.isnan(target) and (
                    close[i] >= target if pos > 0 else close[i] <= target
                )
                if hit_stop or hit_target:
                    pos = 0
            elif (
                not traded
                and m >= self.range_end
                and m < self.entry_until
                and not np.isnan(r_high)
                and (self.max_range is None or r_high - r_low <= self.max_range)
            ):
                width = r_high - r_low
                if close[i] > r_high:
                    pos = 1
                elif close[i] < r_low:
                    pos = -1
                if pos != 0:
                    traded = True
                    stop = (r_low if pos > 0 else r_high) if self.stop == "opposite" else (r_high + r_low) / 2
                    target = (
                        close[i] + pos * self.target_mult * width if self.target_mult else np.nan
                    )
            out[i] = pos
        return pd.Series(out, index=bars.index)

    def target_position(self, bars: pd.DataFrame) -> int:
        return int(self.target_series(bars).iloc[-1]) if len(bars) else 0
