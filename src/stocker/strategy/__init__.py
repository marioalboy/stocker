"""Estratégias: recebem barras fechadas e devolvem a posição desejada."""

from __future__ import annotations

from typing import Any

from .base import Strategy
from .ma_cross import MovingAverageCross

REGISTRY: dict[str, type[Strategy]] = {
    "ma_cross": MovingAverageCross,
}


def build_strategy(spec: dict[str, Any]) -> Strategy:
    params = dict(spec)
    name = params.pop("name", None)
    if name not in REGISTRY:
        raise ValueError(f"estratégia desconhecida {name!r}; disponíveis: {sorted(REGISTRY)}")
    return REGISTRY[name](**params)


__all__ = ["Strategy", "MovingAverageCross", "REGISTRY", "build_strategy"]
