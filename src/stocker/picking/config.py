"""Configuração do stock picking: seção `stock_picking` do config.yaml. Conexão (mt5),
allow_live e dry_run são os mesmos do robô do WIN."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import yaml

from ..config import Config, MT5Config, SessionConfig, _parse_time
from .classify import DEFAULT_MODEL, RELEVANCES
from .news import Stock

# Usadas só se a carteira do Ibovespa não puder ser obtida da B3 nem houver cópia salva.
FALLBACK_STOCKS = (
    Stock("PETR4", "Petrobras", 9512),
    Stock("ITUB4", "Itaú Unibanco", 19348),
    Stock("BBAS3", "Banco do Brasil", 1023),
    Stock("BBDC4", "Bradesco", 906),
    Stock("B3SA3", "B3", 21610, ticker_only=True),
    Stock("SBSP3", "Sabesp", 14443),
    Stock("EQTL3", "Equatorial Energia", 20010),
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
    # None: carteira do dia do Ibovespa (B3). Uma lista aqui substitui o índice.
    stocks: tuple[Stock, ...] | None = None
    timeframe: str = "M5"
    news_time: time = time(9, 40)  # busca e classifica as notícias a partir deste horário
    open_time: time = time(10, 0)
    range_minutes: int = 15
    decision_time: time = time(10, 30)  # primeira avaliação das ações (ranking)
    entry_end: time = time(12, 0)
    # Depois de entry_end e até aqui, o robô segue avaliando e registra no diário, SEM
    # ordem, as ações que atingiriam o gatilho (acao "observacao"), com o resultado
    # simulado até a zeragem: para avaliar se valeria comprar à tarde. None: desliga.
    observe_until: time | None = time(15, 30)
    min_score: int = 8               # pontuação mínima para comprar (máximo 11)
    max_risk_pct: float = 0.02       # risco até o stop por operação, fração de max_total
    market_symbol: str = "BOVA11"    # referência da força relativa
    flatten_at: time = time(16, 30)
    # Tamanho de cada compra: até budget_per_position, em lotes de 100. Se um lote passa
    # disso, compra 1 lote mesmo assim, desde que caiba no total. As posições abertas
    # somadas (preço de entrada x quantidade) nunca passam de max_total.
    budget_per_position: float = 5000.0
    max_total: float = 10000.0
    max_stop_pct: float = 0.03
    min_relevance: str = "media"
    max_daily_loss: float = 300.0
    model: str = DEFAULT_MODEL
    effort: str = "low"
    journal_dir: str = "diario"
    # Pasta para onde o diário (stocker.db) é copiado no fim do dia, ex.: uma pasta do
    # Google Drive para desktop ("G:\\Meu Drive\\stocker"). None: sem backup.
    backup_dir: str | None = None

    def __post_init__(self):
        if self.min_relevance not in RELEVANCES:
            raise ValueError(f"stock_picking.min_relevance: use um de {RELEVANCES}")
        range_end = (datetime.combine(date.min, self.open_time)
                     + timedelta(minutes=self.range_minutes)).time()
        if not (self.news_time < self.entry_end
                and self.open_time < range_end <= self.decision_time < self.entry_end
                < self.flatten_at):
            raise ValueError("stock_picking: é preciso news_time < entry_end e "
                             "open_time + range_minutes <= decision_time < entry_end < "
                             "flatten_at")
        if self.observe_until is not None and not (
                self.entry_end < self.observe_until <= self.flatten_at):
            raise ValueError("stock_picking: é preciso entry_end < observe_until <= flatten_at")
        if not 0 < self.max_risk_pct <= 0.05:
            raise ValueError("stock_picking.max_risk_pct: entre 0 e 0,05")
        if self.budget_per_position <= 0 or self.max_total < self.budget_per_position:
            raise ValueError("stock_picking: é preciso 0 < budget_per_position <= max_total")


def parse_picking(raw: dict[str, Any]) -> tuple[Config, PickingConfig]:
    raw = raw or {}
    section = dict(raw.get("stock_picking") or {})
    for key in ("news_time", "open_time", "decision_time", "entry_end", "observe_until",
                "flatten_at"):
        if section.get(key) is not None:
            section[key] = _parse_time(section[key], key)
    if section.get("stocks"):
        section["stocks"] = tuple(Stock(**s) for s in section["stocks"])
    else:
        section.pop("stocks", None)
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


def resolve_stocks(pick: PickingConfig, day, fetch=None) -> list[Stock]:
    """Lista do config; senão, a carteira do Ibovespa; senão, a lista de reserva."""
    import logging

    from .universe import ibovespa_stocks

    if pick.stocks:
        return list(pick.stocks)
    try:
        kw = {"fetch": fetch} if fetch else {}
        return ibovespa_stocks(day, Path(pick.journal_dir) / "cache", **kw)
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "carteira do Ibovespa indisponível (%s); usando a lista de reserva", exc)
        return list(FALLBACK_STOCKS)
