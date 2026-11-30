"""Estratégias: recebem barras fechadas e devolvem a posição desejada."""

from __future__ import annotations

from typing import Any

from .adx_trend import AdxTrend
from .base import Strategy
from .ma_cross import MovingAverageCross
from .mean_reversion import BollingerVwapReversion
from .opening_range import OpeningRangeBreakout
from .rsi2 import Rsi2Dip

REGISTRY: dict[str, type[Strategy]] = {
    "ma_cross": MovingAverageCross,
    "opening_range": OpeningRangeBreakout,
    "bollinger_vwap": BollingerVwapReversion,
    "adx_trend": AdxTrend,
    "rsi2": Rsi2Dip,
}


def build_strategy(spec: dict[str, Any]) -> Strategy:
    params = dict(spec)
    name = params.pop("name", None)
    if name not in REGISTRY:
        raise ValueError(f"estratégia desconhecida {name!r}; disponíveis: {sorted(REGISTRY)}")
    return REGISTRY[name](**params)


__all__ = [
    "Strategy",
    "MovingAverageCross",
    "OpeningRangeBreakout",
    "BollingerVwapReversion",
    "AdxTrend",
    "Rsi2Dip",
    "REGISTRY",
    "build_strategy",
]
