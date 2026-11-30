from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class Strategy(ABC):
    """Uma estratégia olha as barras FECHADAS e diz a posição desejada.

    `bars` tem índice de tempo e colunas open, high, low, close, volume.
    Retorno: +1 comprado, -1 vendido, 0 zerado.
    """

    #: barras mínimas para o sinal fazer sentido
    warmup: int = 1

    @abstractmethod
    def target_position(self, bars: pd.DataFrame) -> int: ...

    def describe(self, bars: pd.DataFrame) -> dict[str, float]:
        """Indicadores na última barra, para o log do robô (ex.: {"adx": 31.2}).
        Servem para conferir o ao vivo contra o backtest; não influem no sinal."""
        return {}

    def target_series(self, bars: pd.DataFrame) -> pd.Series:
        """Posição desejada ao fim de cada barra (usado no backtest).

        A implementação padrão chama target_position em cada prefixo; as
        estratégias podem sobrescrever com uma versão vetorizada.
        """
        values = [
            self.target_position(bars.iloc[: i + 1]) if i + 1 >= self.warmup else 0
            for i in range(len(bars))
        ]
        return pd.Series(values, index=bars.index, dtype=int)
