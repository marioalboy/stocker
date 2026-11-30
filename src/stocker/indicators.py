"""Indicadores técnicos sobre barras OHLCV (pandas).

Todos recebem séries/DataFrames com índice de tempo e devolvem séries no mesmo índice.
As médias de Wilder (ATR, ADX, IFR) usam alfa = 1/período, como no MT5 e no Profit.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, period: int) -> pd.Series:
    return series.rolling(period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def wilder(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def true_range(bars: pd.DataFrame) -> pd.Series:
    prev_close = bars["close"].shift(1)
    ranges = pd.concat(
        [bars["high"] - bars["low"], (bars["high"] - prev_close).abs(), (bars["low"] - prev_close).abs()],
        axis=1,
    )
    return ranges.max(axis=1)


def atr(bars: pd.DataFrame, period: int = 14) -> pd.Series:
    return wilder(true_range(bars), period)


def adx(bars: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """Colunas plus_di, minus_di e adx."""
    up = bars["high"].diff()
    down = -bars["low"].diff()
    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=bars.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=bars.index)
    tr = wilder(true_range(bars), period)
    plus_di = 100 * wilder(plus_dm, period) / tr
    minus_di = 100 * wilder(minus_dm, period) / tr
    total = (plus_di + minus_di).replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / total
    return pd.DataFrame({"plus_di": plus_di, "minus_di": minus_di, "adx": wilder(dx, period)})


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Índice de força relativa (IFR)."""
    delta = series.diff()
    gain = wilder(delta.clip(lower=0), period)
    loss = wilder(-delta.clip(upper=0), period)
    out = 100 - 100 / (1 + gain / loss)
    # sem perdas no período: IFR = 100; sem ganhos: 0
    out = out.where(loss != 0, 100.0).where(gain != 0, 0.0)
    return out.where(gain.notna())


def bollinger(series: pd.Series, period: int = 20, width: float = 2.0) -> pd.DataFrame:
    """Colunas mid, upper e lower (desvio padrão populacional, como no MT5)."""
    mid = series.rolling(period).mean()
    std = series.rolling(period).std(ddof=0)
    return pd.DataFrame({"mid": mid, "upper": mid + width * std, "lower": mid - width * std})


def session_vwap(bars: pd.DataFrame) -> pd.Series:
    """VWAP que recomeça a cada dia, pelo preço típico (H+L+C)/3."""
    typical = (bars["high"] + bars["low"] + bars["close"]) / 3
    volume = bars["volume"].astype(float)
    day = bars.index.normalize()
    pv = (typical * volume).groupby(day).cumsum()
    vol = volume.groupby(day).cumsum().replace(0, np.nan)
    # sem volume (ex.: dados sem a coluna preenchida): usa a média do preço típico
    fallback = typical.groupby(day).expanding().mean().reset_index(level=0, drop=True)
    return (pv / vol).fillna(fallback)
