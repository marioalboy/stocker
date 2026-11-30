"""Estudo: swing trade só comprado com stop móvel no Ibovespa/BOVA11, contra comprar e
segurar e contra o CDI. Resultados consolidados por ano.

Uso:
    python scripts/estudo_swing.py PRECOS.csv CDI.csv --start 2000-01-01 [--capital 10000]

PRECOS.csv: time,open,high,low,close,volume diário (ex.: scripts/baixar_dados_swing.py).
CDI.csv: time,cdi (taxa diária em fração).
"""

from __future__ import annotations

import argparse
import itertools
import math
from pathlib import Path

import pandas as pd

from stocker.swing import annual_stats, buy_and_hold, calendar_returns, simulate

ENTRIES = [("breakout", n) for n in (20, 50, 100, 200)] + [("sma_cross", n) for n in (50, 100, 200)]
STOPS = [0.05, 0.08, 0.10, 0.15, 0.20, 0.25]


def label(entry: str, period: int, stop: float) -> str:
    name = "rompimento" if entry == "breakout" else "cruza média"
    return f"{name} {period}d, stop {stop:.0%}"


def fmt_row(name: str, s: dict, capital: float) -> str:
    in_mkt = f"{s['in_market']:.0%}" if "in_market" in s else "100%"
    trades = f"{s['trades_per_year']:.1f}" if "trades_per_year" in s else "-"
    return (f"| {name} | {s['cagr']:+.1%} | R$ {capital * s['cagr']:+,.0f} | {s['max_dd']:.0%} "
            f"(R$ {capital * s['max_dd']:,.0f}) | {in_mkt} | {trades} |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("prices")
    ap.add_argument("cdi")
    ap.add_argument("--start", default="2000-01-01")
    ap.add_argument("--cost", type=float, default=0.0005, help="custo por lado (fração)")
    ap.add_argument("--capital", type=float, default=10_000)
    ap.add_argument("--train-years", type=int, default=5)
    ap.add_argument("--no-cdi", action="store_true", help="dinheiro parado não rende")
    ap.add_argument("--short", action="store_true", help="também vende a descoberto")
    ap.add_argument("--robo-desde", metavar="AAAA-MM-DD",
                    help="simula o robô ligado nesta data com --capital, em reais e por ano")
    ap.add_argument("--borrow", type=float, default=0.01,
                    help="aluguel ao ano na venda (fração; padrão 0.01 = 1%%)")
    args = ap.parse_args()

    bars = pd.read_csv(args.prices, parse_dates=["time"], index_col="time")
    bars = bars[bars.index >= args.start]
    cdi = pd.read_csv(args.cdi, parse_dates=["time"], index_col="time")["cdi"]
    cash = None if args.no_cdi else cdi
    cdi_eq = (1 + cdi.reindex(bars.index).fillna(0)).cumprod()

    runs = {}
    for (entry, period), stop in itertools.product(ENTRIES, STOPS):
        runs[(entry, period, stop)] = simulate(bars, entry, period, stop, args.cost, cash,
                                               allow_short=args.short, borrow_rate=args.borrow)

    header = ("| | ao ano | R$ por ano sobre R$ {:,.0f} | pior queda | tempo posicionado | "
              "operações/ano |").format(args.capital)
    sep = "|---|---|---|---|---|---|"
    first, last = bars.index[0], bars.index[-1]
    print(f"# Swing com stop móvel: {Path(args.prices).name}")
    print(f"\n{first:%d/%m/%Y} a {last:%d/%m/%Y}; custo {args.cost:.2%} por lado; dinheiro parado "
          f"{'sem rendimento' if args.no_cdi else 'rende CDI'}; "
          + (f"compra e venda (aluguel {args.borrow:.1%} ao ano)\n" if args.short
             else "só compra\n"))

    # 1) histórico inteiro, parâmetros escolhidos olhando tudo (otimista)
    stats = {k: annual_stats(r.equity, r.in_market, len(r.trades)) for k, r in runs.items()}
    ranked = sorted(stats, key=lambda k: stats[k]["cagr"] / max(stats[k]["max_dd"], 1e-9),
                    reverse=True)
    print("## Histórico inteiro (dentro da amostra: otimista)\n")
    print(header)
    print(sep)
    print(fmt_row("comprar e segurar", annual_stats(buy_and_hold(bars, args.cost)), args.capital))
    print(fmt_row("só CDI", annual_stats(cdi_eq), args.capital).replace("| 100% |", "| 0% |"))
    for k in ranked[:8]:
        print(fmt_row(label(*k), stats[k], args.capital))

    # 2) walk-forward por ano: escolhe nos `train_years` anteriores, testa no ano seguinte
    years = sorted(set(bars.index.year))
    test_years = [y for y in years if y - args.train_years >= years[0]]
    rows, wf_parts, chosen = [], [], {}
    for y in test_years:
        train = (bars.index.year >= y - args.train_years) & (bars.index.year < y)
        test = bars.index.year == y
        best, best_score = None, -math.inf
        for k, r in runs.items():
            s = annual_stats(r.equity[train])
            score = s["cagr"] / max(s["max_dd"], 1e-9)
            if score > best_score:
                best, best_score = k, score
        chosen[y] = best
        eq = runs[best].equity[test]
        prev = runs[best].equity[~test & (bars.index < bars.index[test][0])]
        base = prev.iloc[-1] if len(prev) else eq.iloc[0]
        wf_parts.append(eq / base)
        bh = bars["close"][test]
        bh_prev = bars["close"][bars.index < bh.index[0]].iloc[-1]
        cdi_y = (1 + cdi.reindex(bars.index[test]).fillna(0)).prod() - 1
        rows.append((y, label(*best), eq.iloc[-1] / base - 1, bh.iloc[-1] / bh_prev - 1, cdi_y,
                     float((1 - eq / eq.cummax()).max())))

    wf_eq = pd.concat(wf_parts)
    # encadeia os anos: cada parte começa onde a anterior terminou
    chained, level = [], 1.0
    for part in wf_parts:
        chained.append(part * level)
        level *= part.iloc[-1]
    wf_eq = pd.concat(chained)
    in_test = bars.index >= wf_eq.index[0]
    print(f"\n## Fora da amostra ({wf_eq.index[0]:%Y} a {wf_eq.index[-1]:%Y}): parâmetros escolhidos "
          f"com os {args.train_years} anos anteriores\n")
    print(header)
    print(sep)
    print(fmt_row("walk-forward", annual_stats(wf_eq), args.capital).replace("| 100% | - |", "| - | - |"))
    print(fmt_row("comprar e segurar", annual_stats(buy_and_hold(bars[in_test], args.cost)),
                  args.capital))
    print(fmt_row("só CDI", annual_stats(cdi_eq[in_test]), args.capital).replace("| 100% |", "| 0% |"))
    print("\n| ano | parâmetros escolhidos | estratégia | comprar e segurar | CDI | pior queda no ano |")
    print("|---|---|---|---|---|---|")
    for y, name, ret, bh, c, dd in rows:
        print(f"| {y} | {name} | {ret:+.1%} | {bh:+.1%} | {c:+.1%} | {dd:.0%} |")

    if args.robo_desde:
        robot_report(args, bars, cdi, runs, rows, wf_parts, test_years, chosen)


def robot_report(args, bars, cdi, runs, rows, wf_parts, test_years, chosen) -> None:
    """O robô ligado numa data com `capital`, reescolhendo os parâmetros todo começo de
    ano; em reais, ano a ano, contra comprar e segurar e contra o CDI."""
    start = pd.Timestamp(args.robo_desde)
    years = [y for y in test_years if y >= start.year]
    if not years:
        print(f"\nsem anos de teste a partir de {start:%Y}")
        return
    cap = args.capital
    level = {"robô": cap, "comprar e segurar": cap, "só CDI": cap}
    curves = {k: [] for k in level}
    print(f"\n## Robô ligado em {years[0]} com R$ {cap:,.0f} (parâmetros reescolhidos todo ano)\n")
    print("| ano | parâmetros | operações | robô | comprar e segurar | só CDI |")
    print("|---|---|---|---|---|---|")
    for y in years:
        part = wf_parts[test_years.index(y)]
        test = bars.index.year == y
        close = bars["close"][test]
        prev_close = bars["close"][bars.index < close.index[0]].iloc[-1]
        cdi_curve = (1 + cdi.reindex(bars.index[test]).fillna(0)).cumprod()
        growth = {"robô": part, "comprar e segurar": close / prev_close, "só CDI": cdi_curve}
        cells = []
        for k, g in growth.items():
            curves[k].append(g * level[k])
            gain = level[k] * (g.iloc[-1] - 1)
            cells.append(f"R$ {gain:+,.0f} ({g.iloc[-1] - 1:+.1%})")
            level[k] *= g.iloc[-1]
        key = chosen[y]
        n = sum(t.entry_time.year == y for t in runs[key].trades)
        print(f"| {y} | {label(*key)} | {n} | " + " | ".join(cells) + " |")
    print("\n| | valor final | ganho total | ganho por ano | pior queda |")
    print("|---|---|---|---|---|")
    for k, parts in curves.items():
        curve = pd.concat(parts)
        span = (curve.index[-1] - bars.index[bars.index.year == years[0]][0]).days / 365.25
        per_year = (level[k] / cap) ** (1 / span) - 1
        dd = float((curve.cummax() - curve).max())
        print(f"| {k} | R$ {level[k]:,.0f} | R$ {level[k] - cap:+,.0f} | {per_year:+.1%} "
              f"(R$ {cap * per_year:+,.0f}) | R$ {dd:,.0f} |")


if __name__ == "__main__":
    main()
