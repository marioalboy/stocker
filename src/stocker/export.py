"""Exporta barras fechadas da corretora para CSV, no formato que o backtest lê."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from .broker import Broker, BrokerError

COLUMNS = ["open", "high", "low", "close", "volume"]


def export_bars(
    broker: Broker,
    symbol: str,
    timeframe: str,
    path: str | Path,
    count: int,
    start: date | None = None,
    end: date | None = None,
) -> pd.DataFrame:
    """Busca as últimas `count` barras fechadas, filtra pelo período (fim inclusivo)
    e grava em `path` com as colunas time,open,high,low,close,volume."""
    if start and end and start > end:
        raise ValueError(f"início {start} depois do fim {end}")
    bars = broker.closed_bars(symbol, timeframe, count)
    if start:
        bars = bars[bars.index >= pd.Timestamp(start)]
    if end:
        bars = bars[bars.index < pd.Timestamp(end + timedelta(days=1))]
    if bars.empty:
        raise BrokerError(f"nenhuma barra de {symbol} {timeframe} no período pedido")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = bars[COLUMNS].copy()
    out.index.name = "time"
    out.to_csv(path)
    return out
