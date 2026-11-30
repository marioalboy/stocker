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


def entry_signals(bars: pd.DataFrame, entry: str, entry_period: int) -> np.ndarray:
    close = bars["close"]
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
) -> SwingResult:
    if not 0 < stop_pct < 1:
        raise ValueError("stop_pct precisa estar entre 0 e 1")
    signal = entry_signals(bars, entry, entry_period)
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    idx = bars.index
    rate = (cash_rate.reindex(idx).fillna(0.0).to_numpy(float)
            if cash_rate is not None else np.zeros(len(bars)))

    equity = np.empty(len(bars))
    in_mkt = np.zeros(len(bars), dtype=bool)
    trades: list[SwingTrade] = []
    cash = 1.0
    units = 0.0
    entry_px = stop = top = 0.0
    entry_t = None

    for i in range(len(bars)):
        if units == 0 and i > 0 and signal[i - 1]:
            entry_px, entry_t = o[i], idx[i]
            units = cash * (1 - cost_pct) / entry_px
            cash = 0.0
            stop = entry_px * (1 - stop_pct)
            top = entry_px
        if units > 0:
            in_mkt[i] = True
            exit_px = None
            if o[i] <= stop and entry_t != idx[i]:
                exit_px, reason = o[i], "stop (salto)"
            elif l[i] <= stop:
                exit_px, reason = stop, "stop"
            if exit_px is not None:
                cash = units * exit_px * (1 - cost_pct)
                trades.append(SwingTrade(entry_t, idx[i], entry_px, exit_px,
                                         exit_px / entry_px * (1 - cost_pct) ** 2 - 1, reason))
                units = 0.0
            else:
                top = max(top, c[i])
                stop = max(stop, top * (1 - stop_pct))
        else:
            cash *= 1 + rate[i]
        equity[i] = cash + units * c[i]

    if units > 0:  # posição aberta no fim: marca a mercado como saída
        trades.append(SwingTrade(entry_t, idx[-1], entry_px, c[-1],
                                 c[-1] / entry_px * (1 - cost_pct) ** 2 - 1, "em aberto"))
    return SwingResult(trades, pd.Series(equity, index=idx), pd.Series(in_mkt, index=idx))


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
