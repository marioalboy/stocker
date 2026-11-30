"""Universo do stock picking: as ações da carteira do dia do Ibovespa (site da B3).

Uma ação por empresa (PETR3/PETR4, BBDC3/BBDC4: fica a de maior peso no índice, para a
mesma notícia não comprar duas vezes). O código CVM de cada empresa (para os fatos
relevantes) vem do cadastro de empresas da B3 e fica em cache, porque não muda.
"""

from __future__ import annotations

import base64
import json
import logging
from dataclasses import asdict
from datetime import date
from pathlib import Path

from .news import Fetch, Stock, http_get

log = logging.getLogger(__name__)

B3 = "https://sistemaswebb3-listados.b3.com.br"

# Nome para o Claude e para a busca de notícias. Com query, a busca usa só o ticker:
# nomes ambíguos ("Vale", "Rumo", "Porto Seguro") trariam notícias de outra coisa.
TICKER_ONLY = "ticker"
NAMES: dict[str, tuple[str, str | None]] = {
    "ALOS3": ("Allos", None), "ABEV3": ("Ambev", None), "ASAI3": ("Assaí", None),
    "AURE3": ("Auren Energia", None), "AXIA3": ("Axia Energia (ex-Eletrobras)", None),
    "AZZA3": ("Azzas 2154", None), "B3SA3": ("B3", TICKER_ONLY),
    "BBSE3": ("BB Seguridade", None), "BBDC3": ("Bradesco", None), "BBDC4": ("Bradesco", None),
    "BRAP4": ("Bradespar", None), "BBAS3": ("Banco do Brasil", None),
    "BRAV3": ("Brava Energia", None), "BPAC11": ("BTG Pactual", None),
    "CXSE3": ("Caixa Seguridade", None), "CEAB3": ("C&A Brasil", TICKER_ONLY),
    "CMIG4": ("Cemig", None), "COGN3": ("Cogna", None), "CSMG3": ("Copasa", None),
    "CPLE3": ("Copel", None), "CSAN3": ("Cosan", None), "CPFE3": ("CPFL Energia", None),
    "CMIN3": ("CSN Mineração", None), "CURY3": ("Cury Construtora", TICKER_ONLY),
    "CYRE3": ("Cyrela", None), "DIRR3": ("Direcional Engenharia", None),
    "EMBJ3": ("Embraer", None), "ENGI11": ("Energisa", None), "ENEV3": ("Eneva", None),
    "EGIE3": ("Engie Brasil", None), "EQTL3": ("Equatorial Energia", None),
    "FLRY3": ("Fleury", TICKER_ONLY), "GGBR4": ("Gerdau", None),
    "GOAU4": ("Metalúrgica Gerdau", TICKER_ONLY), "HAPV3": ("Hapvida", None),
    "HYPE3": ("Hypera Pharma", None), "IGTI11": ("Iguatemi", TICKER_ONLY),
    "ISAE4": ("ISA Energia", None), "ITSA4": ("Itaúsa", None), "ITUB4": ("Itaú Unibanco", None),
    "KLBN11": ("Klabin", None), "RENT3": ("Localiza", None), "LREN3": ("Lojas Renner", None),
    "MGLU3": ("Magazine Luiza", None), "POMO4": ("Marcopolo", None),
    "MBRF3": ("MBRF (Marfrig e BRF)", TICKER_ONLY), "BEEF3": ("Minerva Foods", None),
    "MOTV3": ("Motiva (ex-CCR)", TICKER_ONLY), "MRVE3": ("MRV", None),
    "MULT3": ("Multiplan", None), "NATU3": ("Natura", None), "PETR3": ("Petrobras", None),
    "PETR4": ("Petrobras", None), "PSSA3": ("Porto Seguro", TICKER_ONLY), "PRIO3": ("PRIO", None),
    "RADL3": ("Raia Drogasil", None), "RDOR3": ("Rede D'Or", None),
    "RAIL3": ("Rumo", TICKER_ONLY), "SBSP3": ("Sabesp", None),
    "SANB11": ("Santander Brasil", None), "CSNA3": ("CSN Siderúrgica Nacional", None),
    "SMFT3": ("Smart Fit", None), "SUZB3": ("Suzano", None), "TAEE11": ("Taesa", None),
    "VIVT3": ("Telefônica Brasil (Vivo)", None), "TEND3": ("Construtora Tenda", TICKER_ONLY),
    "TIMS3": ("TIM Brasil", TICKER_ONLY), "TOTS3": ("Totvs", None), "UGPA3": ("Ultrapar", None),
    "USIM5": ("Usiminas", None), "VALE3": ("Vale", TICKER_ONLY), "VAMO3": ("Vamos", TICKER_ONLY),
    "VBBR3": ("Vibra Energia", None), "VIVA3": ("Vivara", None), "WEGE3": ("WEG", None),
    "YDUQ3": ("Yduqs", None),
}


def _b3_url(path: str, query: dict) -> str:
    return f"{B3}/{path}/" + base64.b64encode(json.dumps(query).encode()).decode()


def ibovespa_url() -> str:
    return _b3_url("indexProxy/indexCall/GetPortfolioDay",
                   {"language": "pt-br", "pageNumber": 1, "pageSize": 200,
                    "index": "IBOV", "segment": "1"})


def parse_portfolio(data: bytes) -> list[tuple[str, str, float]]:
    """(ticker, nome no pregão, peso %) de cada ação, uma por empresa (a de maior peso)."""
    rows = json.loads(data)["results"]
    best: dict[str, tuple[str, str, float]] = {}
    for r in rows:
        ticker = r["cod"].strip().upper()
        weight = float(str(r["part"]).replace(".", "").replace(",", "."))
        issuer = ticker[:4]
        if issuer not in best or weight > best[issuer][2]:
            best[issuer] = (ticker, r.get("asset", "").strip(), weight)
    return sorted(best.values(), key=lambda x: -x[2])


def cvm_code(issuer: str, fetch: Fetch = http_get) -> int | None:
    url = _b3_url("listedCompaniesProxy/CompanyCall/GetInitialCompanies",
                  {"language": "pt-br", "pageNumber": 1, "pageSize": 120, "company": issuer})
    for r in json.loads(fetch(url)).get("results", []):
        if r.get("issuingCompany", "").upper() == issuer:
            return int(r["codeCVM"])
    return None


def make_stock(ticker: str, asset: str, code: int | None) -> Stock:
    name, query = NAMES.get(ticker, (asset.title() or ticker, TICKER_ONLY))
    return Stock(ticker, name, code, ticker_only=query == TICKER_ONLY)


def ibovespa_stocks(day: date, cache_dir: Path, fetch: Fetch = http_get) -> list[Stock]:
    """Carteira do dia; se a B3 falhar, a última carteira salva. Levanta se não houver
    nenhuma (o chamador decide o que usar)."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    day_file = cache_dir / f"ibovespa-{day.isoformat()}.json"
    if day_file.exists():
        return [Stock(**s) for s in json.loads(day_file.read_text(encoding="utf-8"))]

    codes_file = cache_dir / "cvm_codes.json"
    codes = json.loads(codes_file.read_text(encoding="utf-8")) if codes_file.exists() else {}
    try:
        portfolio = parse_portfolio(fetch(ibovespa_url()))
    except Exception as exc:
        saved = sorted(cache_dir.glob("ibovespa-*.json"))
        if not saved:
            raise
        log.warning("carteira do Ibovespa indisponível (%s); usando %s", exc, saved[-1].name)
        return [Stock(**s) for s in json.loads(saved[-1].read_text(encoding="utf-8"))]

    stocks = []
    for ticker, asset, _weight in portfolio:
        issuer = ticker[:4]
        if issuer not in codes:
            try:
                codes[issuer] = cvm_code(issuer, fetch)
            except Exception as exc:
                log.warning("código CVM de %s indisponível: %s", ticker, exc)
                codes[issuer] = None
        stocks.append(make_stock(ticker, asset, codes[issuer]))
    codes_file.write_text(json.dumps({k: v for k, v in codes.items() if v}, indent=1),
                          encoding="utf-8")
    day_file.write_text(json.dumps([asdict(s) for s in stocks], ensure_ascii=False, indent=1),
                        encoding="utf-8")
    return stocks
