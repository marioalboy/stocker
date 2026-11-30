"""Notícias de cada ação antes da abertura: manchetes do Google Notícias (RSS) e fatos
relevantes / comunicados ao mercado entregues à CVM (base IPE, dados abertos).

A base da CVM é atualizada uma vez por dia (por volta das 07:00) com o que foi entregue
até a véspera: cobre o que as empresas divulgam depois do fechamento. O que sai na
manhã do pregão chega pelo RSS, que é quase em tempo real.
"""

from __future__ import annotations

import io
import logging
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, time
from email.utils import parsedate_to_datetime
from typing import Callable
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import pandas as pd

log = logging.getLogger(__name__)

TZ = ZoneInfo("America/Sao_Paulo")
CVM_IPE_URL = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{year}.zip"
CVM_CATEGORIES = ("Fato Relevante", "Comunicado ao Mercado")
MAX_ITEMS_PER_STOCK = 40


@dataclass(frozen=True)
class Stock:
    ticker: str
    name: str  # nome usado no pedido ao Claude (e na busca, se não for ticker_only)
    cvm_code: int | None = None
    ticker_only: bool = False  # nome ambíguo ("Vale", "Rumo"): busca só pelo ticker


@dataclass(frozen=True)
class NewsItem:
    ticker: str
    source: str
    title: str
    published: datetime  # com fuso; na CVM só há a data de entrega (00:00)
    link: str = ""
    date_only: bool = False


Fetch = Callable[[str], bytes]


def http_get(url: str, timeout: float = 20.0) -> bytes:
    # Identificação genérica: nada do usuário vai no pedido.
    req = urllib.request.Request(url, headers={"User-Agent": "stocker/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URLs fixas)
        return resp.read()


# -- Google Notícias ------------------------------------------------------------------

def google_news_url(stock: Stock) -> str:
    terms = f'"{stock.ticker}"' if stock.ticker_only else f'"{stock.ticker}" OR "{stock.name}"'
    query = f"{terms} when:4d"
    return ("https://news.google.com/rss/search?"
            + urllib.parse.urlencode({"q": query, "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"}))


def parse_google_rss(xml: bytes, ticker: str, since: datetime) -> list[NewsItem]:
    root = ElementTree.fromstring(xml)
    items = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        pub = item.findtext("pubDate")
        if not title or not pub:
            continue
        try:
            published = parsedate_to_datetime(pub).astimezone(TZ)
        except (TypeError, ValueError):
            continue
        if published < since:
            continue
        source = (item.findtext("source") or "").strip()
        suffix = f" - {source}"
        if source and title.endswith(suffix):  # o Google repete o veículo no título
            title = title[: -len(suffix)]
        items.append(NewsItem(ticker, source or "Google Notícias", title, published,
                              (item.findtext("link") or "").strip()))
    return items


# -- CVM -----------------------------------------------------------------------------

def parse_cvm_ipe(zip_bytes: bytes, stocks: list[Stock], since: date) -> list[NewsItem]:
    by_code = {s.cvm_code: s for s in stocks if s.cvm_code}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".csv"))
        df = pd.read_csv(zf.open(name), sep=";", encoding="latin-1", dtype=str)
    df = df[df["Categoria"].isin(CVM_CATEGORIES)]
    df = df[pd.to_numeric(df["Codigo_CVM"], errors="coerce").isin(by_code)]
    df = df[pd.to_datetime(df["Data_Entrega"], errors="coerce").dt.date >= since]
    items = []
    for row in df.itertuples(index=False):
        stock = by_code[int(row.Codigo_CVM)]
        subject = row.Assunto if isinstance(row.Assunto, str) and row.Assunto.strip() else "(sem assunto)"
        delivered = datetime.combine(date.fromisoformat(row.Data_Entrega), time(0), TZ)
        items.append(NewsItem(stock.ticker, "CVM", f"{row.Categoria}: {subject.strip()}",
                              delivered, row.Link_Download or "", date_only=True))
    return items


# -- coleta --------------------------------------------------------------------------

def previous_session_close(day: date, close_time: time = time(17, 0)) -> datetime:
    """Fechamento do pregão anterior (dia útil anterior; feriados não são considerados:
    nesse caso só entram notícias a mais, e o Claude é instruído a descontar as velhas)."""
    prev = pd.Timestamp(day) - pd.offsets.BDay(1)
    return datetime.combine(prev.date(), close_time, TZ)


def collect_news(stocks: list[Stock], since: datetime, fetch: Fetch = http_get,
                 ) -> tuple[dict[str, list[NewsItem]], list[str]]:
    """Notícias de cada ação desde `since`. Falha numa fonte vira aviso, não exceção:
    o robô segue com o que conseguiu (e o diário registra o que faltou)."""
    news: dict[str, list[NewsItem]] = {s.ticker: [] for s in stocks}
    errors: list[str] = []
    for stock in stocks:
        try:
            news[stock.ticker] += parse_google_rss(fetch(google_news_url(stock)), stock.ticker, since)
        except Exception as exc:  # rede, XML inválido...
            errors.append(f"Google Notícias {stock.ticker}: {exc}")
    for year in sorted({since.year, datetime.now(TZ).year}):  # virada do ano: os dois arquivos
        try:
            for item in parse_cvm_ipe(fetch(CVM_IPE_URL.format(year=year)), stocks, since.date()):
                news[item.ticker].append(item)
        except Exception as exc:
            errors.append(f"CVM {year}: {exc}")
    for ticker, items in news.items():
        # mais recentes primeiro; manchetes repetidas (vários veículos) uma vez só
        seen, unique = set(), []
        for it in sorted(items, key=lambda i: i.published, reverse=True):
            key = it.title.lower()
            if key not in seen:
                seen.add(key)
                unique.append(it)
        news[ticker] = unique[:MAX_ITEMS_PER_STOCK]
    for e in errors:
        log.warning("notícias: %s", e)
    return news, errors
