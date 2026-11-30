"""Configuração do stock picking: seção `stock_picking` do config.yaml. Conexão (mt5),
allow_live e dry_run são os mesmos do robô do WIN."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from pathlib import Path
from typing import Any

import yaml

from ..config import Config, MT5Config, SessionConfig, _parse_time
from .classify import DEFAULT_MODEL, RELEVANCES
from .news import Stock

# Ações líquidas com preço abaixo de ~R$ 50 (um lote de 100 cabe em R$ 5 mil), com o
# código da empresa na CVM para buscar fatos relevantes.
DEFAULT_STOCKS = (
    Stock("PETR4", "Petrobras", 9512),
    Stock("ITUB4", "Itaú Unibanco", 19348),
    Stock("BBAS3", "Banco do Brasil", 1023),
    Stock("BBDC4", "Bradesco", 906),
    Stock("B3SA3", "B3", 21610),
    Stock("SBSP3", "Sabesp", 14443),
    Stock("EQTL3", "Equatorial", 20010),
    Stock("ABEV3", "Ambev", 23264),
    Stock("MGLU3", "Magazine Luiza", 22470),
    Stock("RENT3", "Localiza", 19739),
    Stock("VBBR3", "Vibra Energia", 24295),
    Stock("ITSA4", "Itaúsa", 7617),
    Stock("GGBR4", "Gerdau", 3980),
    Stock("UGPA3", "Ultrapar", 18465),
    Stock("BBSE3", "BB Seguridade", 23159),
)


@dataclass(frozen=True)
class PickingConfig:
    stocks: tuple[Stock, ...] = DEFAULT_STOCKS
    timeframe: str = "M5"
    news_time: time = time(9, 40)  # busca e classifica as notícias a partir deste horário
    open_time: time = time(10, 0)
    range_minutes: int = 15
    entry_end: time = time(12, 0)
    flatten_at: time = time(16, 30)
    max_positions: int = 2
    budget_per_position: float = 5000.0
    max_stop_pct: float = 0.03
    min_relevance: str = "media"
    max_daily_loss: float = 300.0
    model: str = DEFAULT_MODEL
    effort: str = "medium"
    journal_dir: str = "diario"

    def __post_init__(self):
        if self.min_relevance not in RELEVANCES:
            raise ValueError(f"stock_picking.min_relevance: use um de {RELEVANCES}")
        if not (self.news_time < self.entry_end
                and self.open_time < self.entry_end < self.flatten_at):
            raise ValueError("stock_picking: é preciso news_time < entry_end e "
                             "open_time < entry_end < flatten_at")
        if self.max_positions < 1 or self.budget_per_position <= 0:
            raise ValueError("stock_picking: max_positions e budget_per_position precisam ser > 0")


def parse_picking(raw: dict[str, Any]) -> tuple[Config, PickingConfig]:
    raw = raw or {}
    section = dict(raw.get("stock_picking") or {})
    for key in ("news_time", "open_time", "entry_end", "flatten_at"):
        if key in section:
            section[key] = _parse_time(section[key], key)
    if "stocks" in section:
        section["stocks"] = tuple(Stock(**s) for s in section["stocks"])
    session_raw = raw.get("session") or {}
    base = Config(
        allow_live=bool(raw.get("allow_live", False)),
        dry_run=bool(raw.get("dry_run", True)),
        mt5=MT5Config(**(raw.get("mt5") or {})),
        session=SessionConfig(timezone=session_raw.get("timezone", SessionConfig.timezone)),
    )
    return base, PickingConfig(**section)


def load_picking(path: str | Path) -> tuple[Config, PickingConfig]:
    with open(path, encoding="utf-8") as fh:
        return parse_picking(yaml.safe_load(fh))
