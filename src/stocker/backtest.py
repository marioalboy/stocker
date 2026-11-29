"""Backtest simples barra a barra.

Regras (conservadoras de propósito):
- o sinal é calculado no fechamento da barra i e executado na ABERTURA da barra i+1;
- stop e alvo são checados pela máxima/mínima de cada barra; se os dois couberem
  na mesma barra, assume-se que o stop foi atingido primeiro;
- depois de um stop/alvo, só reentra quando o sinal mudar;
- custo fixo por lado (corretagem + emolumentos + slippage) em R$ por unidade de volume.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .strategy import Strategy


@dataclass(frozen=True)
class Trade:
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    direction: int
    entry_price: float
    exit_price: float
    volume: float
    pnl: float
    exit_reason: str


@dataclass(frozen=True)
class BacktestResult:
    trades: list[Trade]
    equity: pd.Series  # P&L acumulado após cada trade

    @property
    def net_pnl(self) -> float:
        return sum(t.pnl for t in self.trades)

    @property
    def win_rate(self) -> float:
        return sum(t.pnl > 0 for t in self.trades) / len(self.trades) if self.trades else 0.0

    @property
    def max_drawdown(self) -> float:
        if self.equity.empty:
            return 0.0
        curve = pd.concat([pd.Series([0.0]), self.equity.reset_index(drop=True)])
        return float((curve.cummax() - curve).max())

    def summary(self) -> str:
        return (
            f"operações: {len(self.trades)} | resultado: R$ {self.net_pnl:,.2f} | "
            f"acerto: {self.win_rate:.0%} | drawdown máx.: R$ {self.max_drawdown:,.2f}"
        )


def run_backtest(
    bars: pd.DataFrame,
    strategy: Strategy,
    volume: float = 1,
    point_value: float = 1.0,
    stop_distance: float | None = None,
    take_distance: float | None = None,
    cost_per_side: float = 0.0,
    allow_short: bool = True,
) -> BacktestResult:
    targets = strategy.target_series(bars)
    if not allow_short:
        targets = targets.clip(lower=0)

    trades: list[Trade] = []
    pos = 0
    entry_price = 0.0
    entry_time = None
    blocked_dir = 0  # direção parada por stop/alvo até o sinal mudar

    def close(time, price, reason):
        nonlocal pos
        pnl = (price - entry_price) * pos * volume * point_value - 2 * cost_per_side * volume
        trades.append(Trade(entry_time, time, pos, entry_price, price, volume, pnl, reason))
        pos = 0

    for i in range(1, len(bars)):
        bar = bars.iloc[i]
        t = bars.index[i]
        signal = int(targets.iloc[i - 1])
        if signal != blocked_dir:
            blocked_dir = 0
        desired = 0 if signal == blocked_dir else signal

        # 1) execução na abertura conforme o sinal da barra anterior
        if desired != pos:
            if pos != 0:
                close(t, bar["open"], "sinal")
            if desired != 0:
                pos, entry_price, entry_time = desired, bar["open"], t

        # 2) stop / alvo dentro da barra
        if pos != 0:
            stop = entry_price - pos * stop_distance if stop_distance else None
            take = entry_price + pos * take_distance if take_distance else None
            hit_stop = stop is not None and (bar["low"] <= stop if pos > 0 else bar["high"] >= stop)
            hit_take = take is not None and (bar["high"] >= take if pos > 0 else bar["low"] <= take)
            if hit_stop or hit_take:
                blocked_dir = pos
                close(t, stop if hit_stop else take, "stop" if hit_stop else "alvo")

    if pos != 0:
        close(bars.index[-1], bars["close"].iloc[-1], "fim dos dados")

    equity = pd.Series([tr.pnl for tr in trades], index=[tr.exit_time for tr in trades]).cumsum()
    return BacktestResult(trades=trades, equity=equity)
