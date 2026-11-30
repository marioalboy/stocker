"""Swing trade só comprado com stop móvel percentual, simulado no diário.

Regras (as de um stop de verdade, guardado na corretora e subido todo dia):
- sinal de entrada no fechamento do dia i; compra na abertura do dia i+1 com todo o
  capital (fração de cotas permitida, para não distorcer capitais pequenos);
- o stop nasce `stop_pct` abaixo do preço de entrada e, a cada fechamento, sobe para
  `stop_pct` abaixo do maior fechamento desde a entrada; nunca desce;
- se a mínima do dia toca o stop, sai no stop; se o dia já abre abaixo dele (salto),
  sai na abertura;
- custo `cost_pct` por lado, sobre o valor negociado;
- o dinheiro parado rende `cash_rate` por dia útil (ex.: CDI), opcional.

Sinais de entrada:
- "breakout": fechamento acima do maior fechamento dos `entry_period` dias anteriores;
- "sma_cross": fechamento cruza para cima a média simples de `entry_period` dias.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SwingTrade:
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry_price: float
    exit_price: float
    ret: float  # retorno líquido de custos, em fração
    exit_reason: str


@dataclass(frozen=True)
class SwingResult:
    trades: list[SwingTrade]
    equity: pd.Series  # patrimônio diário, marcado a mercado (capital inicial = 1)
    in_market: pd.Series  # True nos dias com posição
    position: pd.Series | None = None  # +1 comprado, -1 vendido, 0 fora


def entry_signals(bars: pd.DataFrame, entry: str, entry_period: int,
                  side: int = 1) -> np.ndarray:
    """Sinais de compra (side=1) ou, no espelho, de venda (side=-1)."""
    close = bars["close"] * side  # no espelho, "subir" vira cair
    if entry == "breakout":
        prior_high = close.shift(1).rolling(entry_period).max()
        sig = close > prior_high
    elif entry == "sma_cross":
        sma = close.rolling(entry_period).mean()
        above = close > sma
        sig = above & ~above.shift(1, fill_value=True)
    else:
        raise ValueError(f"entrada desconhecida {entry!r}: use 'breakout' ou 'sma_cross'")
    return sig.fillna(False).to_numpy(bool)


def simulate(
    bars: pd.DataFrame,
    entry: str = "breakout",
    entry_period: int = 50,
    stop_pct: float = 0.10,
    cost_pct: float = 0.0005,
    cash_rate: pd.Series | None = None,
    allow_short: bool = False,
    borrow_rate: float = 0.01,
) -> SwingResult:
    """Com `allow_short`, também vende a descoberto no espelho: sinal de venda, stop
    `stop_pct` acima do menor fechamento desde a venda (só desce), saída se a máxima
    tocar o stop (ou na abertura, se o dia já abrir acima). Vendido, o capital fica
    como garantia rendendo `cash_rate` e paga aluguel de `borrow_rate` ao ano sobre o
    valor vendido. Cada posição só termina pelo stop."""
    if not 0 < stop_pct < 1:
        raise ValueError("stop_pct precisa estar entre 0 e 1")
    buy_sig = entry_signals(bars, entry, entry_period, 1)
    sell_sig = entry_signals(bars, entry, entry_period, -1) if allow_short else None
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    idx = bars.index
    rate = (cash_rate.reindex(idx).fillna(0.0).to_numpy(float)
            if cash_rate is not None else np.zeros(len(bars)))

    equity = np.empty(len(bars))
    position = np.zeros(len(bars), dtype=int)
    trades: list[SwingTrade] = []
    cash = 1.0  # comprado: 0 (o capital está nas cotas); vendido: a garantia
    units = 0.0  # cotas: positivo comprado, negativo vendido
    side = 0
    entry_px = stop = extreme = start_equity = 0.0
    entry_t = None

    def close_position(i: int, px: float, reason: str) -> None:
        nonlocal cash, units, side
        if side > 0:
            cash = units * px * (1 - cost_pct)
        else:
            cash += units * (px - entry_px) - abs(units) * px * cost_pct
        ret = cash / start_equity - 1
        trades.append(SwingTrade(entry_t, idx[i], entry_px, px, ret,
                                 reason if side > 0 else f"{reason} (venda)"))
        units, side = 0.0, 0

    for i in range(len(bars)):
        if side == 0 and i > 0:
            new = 1 if buy_sig[i - 1] else -1 if sell_sig is not None and sell_sig[i - 1] else 0
            if new:
                side, entry_px, entry_t, start_equity = new, o[i], idx[i], cash
                if side > 0:
                    units, cash = cash * (1 - cost_pct) / entry_px, 0.0
                else:
                    units = -cash / entry_px
                    cash -= cash * cost_pct
                stop = entry_px * (1 - side * stop_pct)
                extreme = entry_px
        if side != 0:
            position[i] = side
            if side < 0:  # garantia rende; aluguel sobre o valor vendido
                cash *= 1 + rate[i]
                cash -= abs(units) * c[i] * borrow_rate / 252
            gap = entry_t != idx[i] and (o[i] <= stop if side > 0 else o[i] >= stop)
            touched = l[i] <= stop if side > 0 else h[i] >= stop
            if gap:
                close_position(i, o[i], "stop (salto)")
            elif touched:
                close_position(i, stop, "stop")
            elif side > 0:
                extreme = max(extreme, c[i])
                stop = max(stop, extreme * (1 - stop_pct))
            else:
                extreme = min(extreme, c[i])
                stop = min(stop, extreme * (1 + stop_pct))
        else:
            cash *= 1 + rate[i]
        if side > 0:
            equity[i] = units * c[i]
        elif side < 0:
            equity[i] = cash + units * (c[i] - entry_px)
        else:
            equity[i] = cash

    if side != 0:  # posição aberta no fim: marca a mercado como saída
        close_position(len(bars) - 1, c[-1], "em aberto")
    pos = pd.Series(position, index=idx)
    return SwingResult(trades, pd.Series(equity, index=idx), pos != 0, pos)


def buy_and_hold(bars: pd.DataFrame, cost_pct: float = 0.0005) -> pd.Series:
    """Patrimônio de comprar na primeira abertura e segurar (capital inicial = 1)."""
    return bars["close"] / bars["open"].iloc[0] * (1 - cost_pct)


def annual_stats(equity: pd.Series, in_market: pd.Series | None = None,
                 n_trades: int | None = None) -> dict[str, float]:
    """Resumo consolidado por ano: retorno anual composto, pior queda, etc."""
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    start = equity.iloc[0] if equity.iloc[0] > 0 else 1.0
    total = equity.iloc[-1] / start
    cagr = total ** (1 / years) - 1 if years > 0 and total > 0 else float("nan")
    dd = float((1 - equity / equity.cummax()).max())
    daily = equity.pct_change().dropna()
    out = {
        "years": years,
        "cagr": cagr,
        "max_dd": dd,
        "vol": float(daily.std() * math.sqrt(252)),
    }
    if in_market is not None:
        out["in_market"] = float(in_market.mean())
    if n_trades is not None:
        out["trades_per_year"] = n_trades / years if years else 0.0
    return out


def calendar_returns(equity: pd.Series) -> pd.Series:
    """Retorno de cada ano civil (o primeiro e o último podem ser parciais)."""
    last = equity.groupby(equity.index.year).last()
    prev = last.shift(1)
    prev.iloc[0] = equity.iloc[0]
    return last / prev - 1
