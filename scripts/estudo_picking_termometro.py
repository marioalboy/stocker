"""Backtest do termômetro de mercado no stock picking (critérios de gráfico, sem notícias).

Termômetro: variação do mini-índice contínuo (WIN, dados/win_m5.csv) às 09:40 (fechamento
da barra das 09:35) sobre o último fechamento do pregão anterior. O WIN abre às 09:00,
uma hora antes das ações, e antecipa a abertura delas (correlação ~0,94 com o gap
mediano das ações).

Regra base: tendência + volume, carrega com stop móvel 2,5 ATR por até 20 dias.
Variantes: não comprar no dia se o termômetro estiver abaixo de um limite; e/ou vender
as posições carregadas na abertura das ações nesses dias.

Período: o histórico M5 do WIN começa em 05/2023. Escolha: 05/2023 a 12/2024; Fora da
amostra: 2025 até ontem. Resultados por ano em R$ (carteira de R$ 10 mil), com e sem as
operações que estavam abertas no choque de 26/10/2026.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from estudo_picking_grafico import Variant, daily_features, intraday, portfolio, simulate_stock

SHOCK = pd.Timestamp("2026-10-26")


def thermometer(path) -> pd.Series:
    w = pd.read_csv(path, parse_dates=["time"], index_col="time")
    date = w.index.normalize()
    last = w["close"].groupby(date).last()
    morning = w[w.index.hour * 60 + w.index.minute <= 9 * 60 + 35]
    at940 = morning["close"].groupby(morning.index.normalize()).last()
    return (at940 / last.shift(1) - 1).dropna()


BASE = dict(filters=("tendencia", "volume"), carry=True, trail_atr=2.5, max_days=20)
VARIANTS = [Variant("sem termômetro", **BASE)]
for thr in (0.0, -0.005, -0.01, -0.02):
    VARIANTS.append(Variant(f"não compra se WIN < {thr:+.1%}", thermo_min=thr, **BASE))
for thr in (-0.01, -0.02):
    VARIANTS.append(Variant(f"não compra e vende carregadas se WIN < {thr:+.1%}",
                            thermo_min=thr, thermo_exit=thr, **BASE))


def stats(pf: pd.DataFrame, a, b) -> dict:
    years = (b - a).days / 365.25
    eq = pf.sort_values("exit_time")["pnl"].cumsum() if len(pf) else pd.Series([0.0])
    return {"R$/ano": pf["pnl"].sum() / years if len(pf) else 0.0,
            "pior queda": float((eq.cummax().clip(lower=0) - eq).max()),
            "operadas": len(pf),
            "anos": pf.groupby(pf["entry_time"].dt.year)["pnl"].sum().to_dict() if len(pf) else {}}


def brl(x):
    return f"R$ {x:+,.0f}".replace(",", ".")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="dados/picking")
    ap.add_argument("--win", default="dados/win_m5.csv")
    ap.add_argument("--start", default="2023-05-03")
    ap.add_argument("--split", default="2025-01-01")
    ap.add_argument("--out")
    args = ap.parse_args()
    start, split = pd.Timestamp(args.start), pd.Timestamp(args.split)
    end = pd.Timestamp.today().normalize()
    market = thermometer(args.win)

    data = {}
    for f in sorted(Path(args.data).glob("*_m5.csv.gz")):
        t = f.name.split("_")[0]
        m5 = pd.read_csv(f, parse_dates=["time"], index_col="time")
        d1 = pd.read_csv(f.with_name(f"{t}_d1.csv.gz"), parse_dates=["time"], index_col="time")
        m5 = m5[(m5.index >= "2023-01-01") & (m5.index < end)]  # aquecimento das médias
        data[t] = (intraday(m5, daily_features(d1)), d1[d1.index < end])
    print(f"{len(data)} ações; termômetro em {len(market)} pregões", flush=True)

    blocked = {thr: (market[(market.index >= start)] < thr).mean() for thr in (0, -0.005, -0.01, -0.02)}
    lines = ["# Termômetro de mercado (WIN às 09:40)\n",
             f"Escolha: {start:%d/%m/%Y} a {split - pd.Timedelta(days=1):%d/%m/%Y}. Fora da "
             f"amostra: {split:%d/%m/%Y} a {end - pd.Timedelta(days=1):%d/%m/%Y}. Regra base: "
             "tendência + volume, carrega com stop móvel 2,5 ATR até 20 dias. Carteira de "
             "R$ 10 mil, custo 0,05% ida e volta, sem IR. \"Sem 26/10\" exclui as operações "
             "que estavam abertas no choque pós-eleição de 26/10/2026.\n",
             "Dias bloqueados por limite: " + ", ".join(
                 f"WIN < {k:+.1%}: {v:.0%} dos pregões" for k, v in blocked.items()) + "\n",
             "| variante | escolha R$/ano | escolha por ano | FA R$/ano | FA por ano | "
             "FA sem 26/10 R$/ano | FA pior queda | FA pior queda sem 26/10 | operadas FA |",
             "|---|---|---|---|---|---|---|---|---|"]
    for v in VARIANTS:
        tr = pd.DataFrame([x for t, (df, d1) in data.items()
                           for x in simulate_stock(t, df, d1, v, market)])
        tr = tr[tr["entry_time"] >= start]
        ins = portfolio(tr[tr["entry_time"] < split])
        oos_tr = tr[(tr["entry_time"] >= split) & (tr["entry_time"] < end)]
        oos = portfolio(oos_tr)
        hit = (oos["entry_time"] < SHOCK) & (oos["exit_time"] >= SHOCK)
        si, so, sx = stats(ins, start, split), stats(oos, split, end), stats(oos[~hit], split, end)
        fy = lambda d: ", ".join(f"{y}: {brl(x)}" for y, x in d.items())
        lines.append(f"| {v.name} | {brl(si['R$/ano'])} | {fy(si['anos'])} | **{brl(so['R$/ano'])}** | "
                     f"{fy(so['anos'])} | {brl(sx['R$/ano'])} | R$ {so['pior queda']:,.0f} | "
                     f"R$ {sx['pior queda']:,.0f} | {so['operadas']} |".replace(",", ".")
                     .replace(". 2", ", 2"))
        shock = oos[hit]
        if len(shock):
            lines[-1] += ""
            print(f"  {v.name}: abertas em 26/10: " + ", ".join(
                f"{r.ticker} {brl(r.pnl)}" for r in shock.itertuples()), flush=True)
        print(f"{v.name} ok", flush=True)
    text = "\n".join(lines) + "\n"
    print("\n" + text)
    if args.out:
        Path(args.out).write_text(text + "\n" + __doc__, encoding="utf-8")


if __name__ == "__main__":
    main()
