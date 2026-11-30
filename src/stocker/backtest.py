"""Backtest simples barra a barra.

Regras (conservadoras de propósito):
- o sinal é calculado no fechamento da barra i e executado na ABERTURA da barra i+1;
- stop e alvo são checados pela máxima/mínima de cada barra; se os dois couberem
  na mesma barra, assume-se que o stop foi atingido primeiro; se a barra abrir além
  do nível (salto), a execução é na abertura;
- depois de um stop/alvo, só reentra quando o sinal mudar;
- custo fixo por lado (corretagem + emolumentos + slippage) em R$ por unidade de volume;
- regras de sessão opcionais, como no robô ao vivo: entradas só com a barra começando
  entre `entry_start` e `entry_end`; com `flatten_at`, zera na abertura da primeira barra
  a partir desse horário (ou no fechamento da última barra do dia, se não houver).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time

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

    def between(self, start=None, end=None) -> "BacktestResult":
        """Só as operações abertas no período (`end` exclusivo). Equivale a rodar só no
        período quando as operações são independentes (day trade)."""
        trades = [t for t in self.trades
                  if (start is None or t.entry_time >= start)
                  and (end is None or t.entry_time < end)]
        return BacktestResult(trades=trades, equity=_equity(trades))

    def by_year(self) -> pd.DataFrame:
        """Operações, resultado, acerto e drawdown de cada ano (pela data de entrada)."""
        rows = []
        for year in sorted({t.entry_time.year for t in self.trades}):
            sub = self.between(pd.Timestamp(year, 1, 1), pd.Timestamp(year + 1, 1, 1))
            rows.append({"year": year, "trades": len(sub.trades), "pnl": sub.net_pnl,
                         "win_rate": sub.win_rate, "max_dd": sub.max_drawdown})
        return pd.DataFrame(rows, columns=["year", "trades", "pnl", "win_rate", "max_dd"])


def _equity(trades: list[Trade]) -> pd.Series:
    return pd.Series([t.pnl for t in trades], index=[t.exit_time for t in trades],
                     dtype=float).cumsum()


def run_backtest(
    bars: pd.DataFrame,
    strategy: Strategy,
    volume: float = 1,
    point_value: float = 1.0,
    stop_distance: float | None = None,
    take_distance: float | None = None,
    cost_per_side: float = 0.0,
    allow_short: bool = True,
    entry_start: time | None = None,
    entry_end: time | None = None,
    flatten_at: time | None = None,
) -> BacktestResult:
    targets = strategy.target_series(bars)
    if not allow_short:
        targets = targets.clip(lower=0)

    trades: list[Trade] = []
    pos = 0
    entry_price = 0.0
    entry_time = None
    blocked_dir = 0  # direção parada por stop/alvo até o sinal mudar

    def close(when, price, reason):
        nonlocal pos
        pnl = (price - entry_price) * pos * volume * point_value - 2 * cost_per_side * volume
        trades.append(Trade(entry_time, when, pos, entry_price, price, volume, pnl, reason))
        pos = 0

    def entries_allowed(clock: time) -> bool:
        return (entry_start is None or clock >= entry_start) and (
            entry_end is None or clock < entry_end
        )

    # arrays em vez de bars.iloc[i]: o laço roda centenas de vezes na otimização
    index = bars.index
    opens, highs, lows, closes = (bars[c].to_numpy(float) for c in ("open", "high", "low", "close"))
    signals = targets.to_numpy(int)
    days = index.normalize()
    clock = [t.time() for t in index] if (flatten_at or entry_start or entry_end) else None

    for i in range(1, len(bars)):
        t = index[i]
        if flatten_at is not None and pos != 0 and days[i] != days[i - 1]:
            close(index[i - 1], closes[i - 1], "zeragem")

        signal = int(signals[i - 1])
        if signal != blocked_dir:
            blocked_dir = 0
        desired = 0 if signal == blocked_dir else signal
        reason = "sinal"
        if flatten_at is not None and clock[i] >= flatten_at:
            desired, reason = 0, "zeragem"
        elif desired not in (0, pos) and clock is not None and not entries_allowed(clock[i]):
            desired = 0  # fora da janela: não abre nem vira, só zera

        # 1) execução na abertura conforme o sinal da barra anterior
        if desired != pos:
            if pos != 0:
                close(t, opens[i], reason)
            if desired != 0:
                pos, entry_price, entry_time = desired, opens[i], t

        # 2) stop / alvo dentro da barra
        if pos != 0:
            stop = entry_price - pos * stop_distance if stop_distance else None
            take = entry_price + pos * take_distance if take_distance else None
            hit_stop = stop is not None and (lows[i] <= stop if pos > 0 else highs[i] >= stop)
            hit_take = take is not None and (highs[i] >= take if pos > 0 else lows[i] <= take)
            if hit_stop or hit_take:
                blocked_dir = pos
                level = stop if hit_stop else take
                # Se a barra já abriu além do nível (salto de preço), a ordem executa na
                # abertura, não no nível: pior no stop, melhor no alvo.
                if hit_stop:
                    fill = min(opens[i], level) if pos > 0 else max(opens[i], level)
                else:
                    fill = max(opens[i], level) if pos > 0 else min(opens[i], level)
                close(t, fill, "stop" if hit_stop else "alvo")

    if pos != 0:
        close(index[-1], closes[-1], "fim dos dados")

    return BacktestResult(trades=trades, equity=_equity(trades))
