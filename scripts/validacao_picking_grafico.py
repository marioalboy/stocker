"""Validação Fora da amostra do score de gráfico do stock picking.

1. Grade de variantes (filtros x forma de sair), simulada no histórico inteiro.
2. Escolha da melhor SÓ pelo período de escolha (padrão: 01/07/2022 a 31/12/2024).
3. Resultado de todas no período Fora da amostra (01/01/2025 até ontem), cada período
   com a carteira começando zerada em R$ 10 mil.
4. Teste do efeito de seleção: a carteira só cabe parte dos sinais (ordem de chegada).
   Refaz a carteira N vezes sorteando a ordem dos sinais da mesma barra, e calcula o
   resultado "sem limite de capital" (R$ 5 mil em cada sinal) para ver se o ganho vem
   da regra ou de quais sinais couberam.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from estudo_picking_grafico import FILTERS, Variant, daily_features, intraday, portfolio, \
    simulate_stock

FILTER_SETS = {
    "rompimento": (),
    "tend+vol": ("tendencia", "volume"),
    "tend+vol+nao_esticada": ("tendencia", "volume", "nao_esticada"),
    "todos sem vwap": tuple(f for f in FILTERS if f != "vwap"),
}
EXITS = {
    "zera no dia": dict(carry=False),
    "carrega 1,5 ATR 10d": dict(carry=True, trail_atr=1.5, max_days=10),
    "carrega 2 ATR 15d": dict(carry=True, trail_atr=2.0, max_days=15),
    "carrega 2,5 ATR 20d": dict(carry=True, trail_atr=2.5, max_days=20),
    "carrega 3 ATR 30d": dict(carry=True, trail_atr=3.0, max_days=30),
}


def period_stats(tr: pd.DataFrame, start, end) -> dict:
    t = tr[(tr["entry_time"] >= start) & (tr["entry_time"] < end)]
    pf = portfolio(t)
    years = (end - start).days / 365.25
    eq = pf.sort_values("exit_time")["pnl"].cumsum() if len(pf) else pd.Series([0.0])
    return {"sinais": len(t), "operadas": len(pf),
            "acerto": (pf["pnl"] > 0).mean() if len(pf) else np.nan,
            "R$/ano": pf["pnl"].sum() / years if len(pf) else 0.0,
            "sem_limite/ano": (t["ret"] * 5000).sum() / years,
            "ret_medio_sinal": t["ret"].mean(),
            "max_dd": float((eq.cummax().clip(lower=0) - eq).max()),
            "anos": pf.groupby(pf["entry_time"].dt.year)["pnl"].sum().to_dict() if len(pf) else {}}


def shuffled(tr: pd.DataFrame, start, end, n: int, seed=1) -> np.ndarray:
    t = tr[(tr["entry_time"] >= start) & (tr["entry_time"] < end)].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        order = t.assign(_r=rng.random(len(t))).sort_values(["entry_time", "_r"])
        out.append(portfolio_in_order(order)["pnl"].sum())
    return np.array(out)


def portfolio_in_order(trades, total=10_000, budget=5_000, lot=100):
    open_pos, rows = [], []
    for t in trades.itertuples():
        open_pos = [(x, v) for x, v in open_pos if x > t.entry_time]
        available = total - sum(v for _, v in open_pos)
        qty = int(min(budget, available) // (t.entry * lot) * lot)
        if qty == 0 and t.entry * lot <= available:
            qty = lot
        if qty == 0:
            continue
        value = qty * t.entry
        open_pos.append((t.exit_time, value))
        rows.append({"pnl": value * t.ret})
    return pd.DataFrame(rows, columns=["pnl"])


def brl(x):
    return f"R$ {x:+,.0f}".replace(",", ".")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="dados/picking")
    ap.add_argument("--start", default="2022-07-01")
    ap.add_argument("--split", default="2025-01-01", help="início do Fora da amostra")
    ap.add_argument("--end", default=None, help="exclusivo (padrão: hoje)")
    ap.add_argument("--shuffles", type=int, default=200)
    ap.add_argument("--out")
    args = ap.parse_args()
    start, split = pd.Timestamp(args.start), pd.Timestamp(args.split)
    end = pd.Timestamp(args.end) if args.end else pd.Timestamp.today().normalize()

    data = {}
    for f in sorted(Path(args.data).glob("*_m5.csv.gz")):
        t = f.name.split("_")[0]
        m5 = pd.read_csv(f, parse_dates=["time"], index_col="time")
        d1 = pd.read_csv(f.with_name(f"{t}_d1.csv.gz"), parse_dates=["time"], index_col="time")
        data[t] = (intraday(m5[m5.index < end], daily_features(d1)), d1[d1.index < end])
    print(f"{len(data)} ações", flush=True)

    rows, trades = [], {}
    for fname, fset in FILTER_SETS.items():
        for ename, ex in EXITS.items():
            name = f"{fname} | {ename}"
            v = Variant(name, fset, **ex)
            tr = pd.DataFrame([x for t, (df, d1) in data.items()
                               for x in simulate_stock(t, df, d1, v)])
            trades[name] = tr
            ins, oos = period_stats(tr, start, split), period_stats(tr, split, end)
            rows.append({"variante": name, "esc R$/ano": ins["R$/ano"],
                         "esc dd": ins["max_dd"], "esc anos": ins["anos"],
                         "FA R$/ano": oos["R$/ano"], "FA dd": oos["max_dd"],
                         "FA sem limite/ano": oos["sem_limite/ano"],
                         "FA ret sinal": oos["ret_medio_sinal"], "FA acerto": oos["acerto"],
                         "FA operadas": oos["operadas"], "FA anos": oos["anos"],
                         "esc sem limite/ano": ins["sem_limite/ano"]})
            print(f"{name}: escolha {brl(ins['R$/ano'])}/ano, FA {brl(oos['R$/ano'])}/ano",
                  flush=True)
    res = pd.DataFrame(rows).sort_values("esc R$/ano", ascending=False).reset_index(drop=True)
    best = res.iloc[0]["variante"]

    lines = [f"# Validação Fora da amostra do score de gráfico\n",
             f"Escolha: {start:%d/%m/%Y} a {split - pd.Timedelta(days=1):%d/%m/%Y}. "
             f"Fora da amostra: {split:%d/%m/%Y} a {end - pd.Timedelta(days=1):%d/%m/%Y}. "
             "Carteira de R$ 10 mil zerada em cada período, valores em R$ por ano, custo "
             "0,05% ida e volta, sem IR. \"Sem limite\" = R$ 5 mil em cada sinal, sem "
             "limite de capital (mostra se a regra ganha sem depender de quais sinais "
             "couberam).\n",
             "| # | variante | escolha R$/ano | escolha sem limite | FA R$/ano | FA por ano | "
             "FA sem limite | FA ret. médio sinal | FA acerto | FA pior queda |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in res.iterrows():
        anos = ", ".join(f"{y}: {brl(v)}" for y, v in r["FA anos"].items())
        lines.append(f"| {i + 1} | {r['variante']} | {brl(r['esc R$/ano'])} | "
                     f"{brl(r['esc sem limite/ano'])} | **{brl(r['FA R$/ano'])}** | {anos} | "
                     f"{brl(r['FA sem limite/ano'])} | {r['FA ret sinal']:+.2%} | "
                     f"{r['FA acerto']:.0%} | R$ {r['FA dd']:,.0f} |".replace(",", "."))

    lines.append(f"\n## Efeito de seleção\n\nOrdem dos sinais da mesma barra sorteada "
                 f"{args.shuffles} vezes (resultado total do período, R$).\n")
    lines.append("| variante | período | regra atual | p5 | mediana | p95 | % sorteios no lucro |")
    lines.append("|---|---|---|---|---|---|---|")
    check = list(dict.fromkeys([best] + list(res["variante"].head(3)) +
                               ["tend+vol | carrega 2,5 ATR 20d"]))
    for name in check:
        for pname, (a, b) in (("escolha", (start, split)), ("Fora da amostra", (split, end))):
            base = period_stats(trades[name], a, b)
            years = (b - a).days / 365.25
            sims = shuffled(trades[name], a, b, args.shuffles)
            lines.append(f"| {name} | {pname} | {brl(base['R$/ano'] * years)} | "
                         f"{brl(np.percentile(sims, 5))} | {brl(np.median(sims))} | "
                         f"{brl(np.percentile(sims, 95))} | {(sims > 0).mean():.0%} |")
        print(f"sorteio {name} ok", flush=True)
    lines.append(f"\nVariante escolhida pelo período de escolha: **{best}**.")
    text = "\n".join(lines) + "\n"
    print("\n" + text)
    if args.out:
        Path(args.out).write_text(text + "\n" + __doc__, encoding="utf-8")


if __name__ == "__main__":
    main()
