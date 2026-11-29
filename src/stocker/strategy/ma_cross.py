from __future__ import annotations

import numpy as np
import pandas as pd

from .base import Strategy


class MovingAverageCross(Strategy):
    """Exemplo didático: comprado com a média rápida acima da lenta, vendido abaixo.

    Não é uma estratégia validada; serve para exercitar a infraestrutura.
    """

    def __init__(self, fast: int = 9, slow: int = 21):
        if not 0 < fast < slow:
            raise ValueError("ma_cross: precisa 0 < fast < slow")
        self.fast = fast
        self.slow = slow
        self.warmup = slow

    def target_series(self, bars: pd.DataFrame) -> pd.Series:
        close = bars["close"]
        fast = close.rolling(self.fast).mean()
        slow = close.rolling(self.slow).mean()
        signal = np.sign(fast - slow).fillna(0).astype(int)
        return pd.Series(signal, index=bars.index)

    def target_position(self, bars: pd.DataFrame) -> int:
        if len(bars) < self.warmup:
            return 0
        return int(self.target_series(bars).iloc[-1])
