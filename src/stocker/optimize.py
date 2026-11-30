"""Otimização de parâmetros com validação walk-forward.

Cada combinação da grade roda uma vez sobre todo o histórico. Depois, para cada
janela, escolhe-se a melhor combinação nos `train_months` anteriores e mede-se o
resultado dela nos `test_months` seguintes, que não participaram da escolha. Só a soma
dessas janelas de teste ("fora da amostra") indica o que esperar da estratégia.

Fatiar as operações de um único backtest por janela só equivale a rodar o backtest em
cada janela porque as estratégias de day trade recomeçam todo dia; por isso a
otimização exige `day_trade: true`.
"""

from __future__ import annotations

import itertools
import math
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from .backtest import run_backtest
from .strategy import build_strategy

# Grades padrão: poucos valores por parâmetro, espalhados, para não "decorar" o histórico.
DEFAULT_GRIDS: dict[str, dict[str, list]] = {
    "opening_range": {
        "range_minutes": [15, 30, 45, 60],
        "entry_until": ["10:30", "11:30", "13:00"],
        "stop": ["opposite", "mid"],
        "target_mult": [None, 1.0, 1.5, 2.0, 3.0],
        "max_range": [None, 600, 1000, 1500],
    },
    "bollinger_vwap": {
        "period": [10, 20, 30],
        "width": [1.5, 2.0, 2.5, 3.0],
        "use_vwap": [True, False],
        "exit_at": ["mid", "vwap"],
        "stop_atr": [1.5, 2.0, 3.0],
        "max_bars": [12, 24, 48],
    },
    "adx_trend": {
        "adx_period": [10, 14, 20, 28],
        "adx_min": [20, 25, 30, 35, 40],
        "atr_mult": [1.5, 2.0, 3.0, 4.0],
        "intraday": [True],
    },
}

TRADE_COLUMNS = ["entry_time", "exit_time", "pnl"]


def param_grid(name: str, grid: dict[str, list]) -> list[dict[str, Any]]:
    keys = list(grid)
    return [{"name": name, **dict(zip(keys, values))}
            for values in itertools.product(*(grid[k] for k in keys))]


def resample_bars(bars: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Agrupa barras em um timeframe maior (ex.: M5 -> M15), alinhado à hora cheia."""
    unit, n = timeframe[0].upper(), int(timeframe[1:])
    rule = {"M": f"{n}min", "H": f"{n}h", "D": f"{n}D"}[unit]
    out = bars.resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    return out.dropna(subset=["open"])


# -- métricas ---------------------------------------------------------------------


def metrics(trades: pd.DataFrame, days: pd.DatetimeIndex) -> dict[str, float]:
    """Resumo de um conjunto de operações. `days` são os pregões do período: os dias
    sem operação entram com resultado zero no índice de Sharpe."""
    pnl = trades["pnl"]
    n = len(trades)
    gross_win = pnl[pnl > 0].sum()
    gross_loss = -pnl[pnl < 0].sum()
    curve = np.concatenate([[0.0], pnl.cumsum().to_numpy()])
    daily = pnl.groupby(trades["exit_time"].dt.normalize()).sum().reindex(days, fill_value=0.0)
    std = daily.std()
    return {
        "trades": n,
        "pnl": float(pnl.sum()),
        "win_rate": float((pnl > 0).mean()) if n else 0.0,
        "profit_factor": float(gross_win / gross_loss) if gross_loss else math.inf if n else 0.0,
        "max_dd": float((np.maximum.accumulate(curve) - curve).max()),
        "sharpe": float(daily.mean() / std * math.sqrt(252)) if n and std > 0 else 0.0,
    }


# -- execução da grade ------------------------------------------------------------

_BARS: pd.DataFrame | None = None
_BT_KWARGS: dict[str, Any] = {}


def _init_worker(bars: pd.DataFrame, bt_kwargs: dict[str, Any]) -> None:
    global _BARS, _BT_KWARGS
    _BARS, _BT_KWARGS = bars, bt_kwargs


def _run_one(spec: dict[str, Any]) -> pd.DataFrame | None:
    try:
        strategy = build_strategy(spec)
    except ValueError:
        return None  # combinação inválida (ex.: entry_until antes do fim da faixa)
    result = run_backtest(_BARS, strategy, **_BT_KWARGS)
    return pd.DataFrame(
        [(t.entry_time, t.exit_time, t.pnl) for t in result.trades], columns=TRADE_COLUMNS
    ).astype({"entry_time": "datetime64[ns]", "exit_time": "datetime64[ns]", "pnl": float})


def run_grid(
    bars: pd.DataFrame,
    specs: list[dict[str, Any]],
    bt_kwargs: dict[str, Any],
    jobs: int | None = None,
) -> list[tuple[dict[str, Any], pd.DataFrame]]:
    """Roda o backtest de cada combinação; devolve (parâmetros, operações) das válidas."""
    jobs = jobs or os.cpu_count() or 1
    if jobs == 1:
        _init_worker(bars, bt_kwargs)
        results = [_run_one(s) for s in specs]
    else:
        with ProcessPoolExecutor(jobs, initializer=_init_worker,
                                 initargs=(bars, bt_kwargs)) as pool:
            results = list(pool.map(_run_one, specs, chunksize=4))
    return [(s, r) for s, r in zip(specs, results) if r is not None]


# -- walk-forward -----------------------------------------------------------------


@dataclass(frozen=True)
class Window:
    train_start: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp  # exclusivo


def make_windows(index: pd.DatetimeIndex, train_months: int, test_months: int) -> list[Window]:
    """Janelas em meses de calendário: o treino começa no primeiro mês completo."""
    first = index[0].normalize()
    start = first if first.day == 1 else first + pd.offsets.MonthBegin(1)
    end = index[-1].normalize() + pd.Timedelta(days=1)
    windows = []
    test_start = start + pd.DateOffset(months=train_months)
    while test_start < end:
        windows.append(Window(test_start - pd.DateOffset(months=train_months), test_start,
                              min(test_start + pd.DateOffset(months=test_months), end)))
        test_start += pd.DateOffset(months=test_months)
    return windows


def _slice(trades: pd.DataFrame, start, end) -> pd.DataFrame:
    t = trades["entry_time"]
    return trades[(t >= start) & (t < end)]


def _days(days: pd.DatetimeIndex, start, end) -> pd.DatetimeIndex:
    return days[(days >= start) & (days < end)]


@dataclass(frozen=True)
class WindowChoice:
    window: Window
    spec: dict[str, Any] | None  # None = nenhuma combinação boa no treino: fica de fora
    train: dict[str, float] | None
    test: dict[str, float]


@dataclass(frozen=True)
class WalkForwardResult:
    choices: list[WindowChoice]
    oos_trades: pd.DataFrame
    oos_metrics: dict[str, float]


def walk_forward(
    runs: list[tuple[dict[str, Any], pd.DataFrame]],
    days: pd.DatetimeIndex,
    windows: list[Window],
    min_trades: int = 30,
) -> WalkForwardResult:
    """Em cada janela, escolhe a combinação de maior Sharpe no treino (com pelo menos
    `min_trades` operações). Se nenhuma tiver Sharpe positivo, não opera no teste."""
    empty = pd.DataFrame(columns=TRADE_COLUMNS).astype(
        {"entry_time": "datetime64[ns]", "exit_time": "datetime64[ns]", "pnl": float})
    choices, oos = [], []
    for w in windows:
        train_days = _days(days, w.train_start, w.test_start)
        best = None
        for spec, trades in runs:
            tr = _slice(trades, w.train_start, w.test_start)
            if len(tr) < min_trades:
                continue
            m = metrics(tr, train_days)
            if best is None or m["sharpe"] > best[1]["sharpe"]:
                best = (spec, m, trades)
        test_days = _days(days, w.test_start, w.test_end)
        if best is None or best[1]["sharpe"] <= 0:
            choices.append(WindowChoice(w, None, best[1] if best else None,
                                        metrics(empty, test_days)))
            continue
        spec, train_m, trades = best
        te = _slice(trades, w.test_start, w.test_end)
        choices.append(WindowChoice(w, spec, train_m, metrics(te, test_days)))
        oos.append(te)

    oos_trades = pd.concat(oos, ignore_index=True) if oos else empty
    all_test_days = _days(days, windows[0].test_start, windows[-1].test_end) if windows else days
    return WalkForwardResult(choices, oos_trades, metrics(oos_trades, all_test_days))


def fixed_params_oos(
    trades: pd.DataFrame, days: pd.DatetimeIndex, windows: list[Window]
) -> dict[str, float]:
    """Resultado de uma combinação fixa no mesmo período de teste do walk-forward."""
    start, end = windows[0].test_start, windows[-1].test_end
    return metrics(_slice(trades, start, end), _days(days, start, end))
