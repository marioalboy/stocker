"""Rotação semanal por força relativa (momento) nas ações do Ibovespa, só compra.

Toda semana, no fechamento do último pregão, ordena as ações pelo retorno dos últimos
L pregões (mais forte que o Ibovespa = BOVA11) e fica com as N mais fortes que estejam em
tendência de alta (fechamento > MM50) e acima do BOVA11 no período. Ordens na abertura do
pregão seguinte. Uma ação só sai na rotação se cair para fora das 2N primeiras (folga
para não girar à toa), se perder a tendência, ou no stop móvel (maior fechamento - k ATR,
verificado todo dia; abre abaixo: sai na abertura). Filtro de mercado opcional: com o
BOVA11 abaixo da MM200, não compra (as posições seguem com o stop).

Tamanho: até R$ 10 mil / N por ação, em lotes de 100 (1 lote se a ação for cara e
couber no caixa), limitado a 2% do capital de risco até o stop inicial. Sem
alavancagem. Custo 0,05% ida e volta, sem IR. Capital fixo de R$ 10 mil (sem juros
compostos), resultado por ano.

Parâmetros escolhidos só no período de escolha; conferidos Fora da amostra. Comparação
com comprar e segurar o BOVA11 (sem viés de sobrevivência) e as 74 ações (com viés).
"""
from __future__ import annotations

import argparse
import itertools
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

COST_SIDE = 0.00025
CAPITAL = 10_000.0
LOT = 100
SHOCK = pd.Timestamp("2026-10-26")


@dataclass(frozen=True)
class Params:
    lookback: int = 120
    n: int = 4
    stop_atr: float = 3.0
    regime: bool = False
    max_risk: float = 0.02

    def name(self):
        return (f"{self.lookback}d, top {self.n}, stop {self.stop_atr:g} ATR"
                + (", filtro de mercado" if self.regime else ""))


def load(data_dir, market_path, end, pattern="*_d1.csv.gz"):
    frames = {k: {} for k in ("open", "high", "low", "close", "volume")}
    for f in sorted(Path(data_dir).glob(pattern)):
        t = f.name.split("_")[0].split(".")[0]
        d = pd.read_csv(f, parse_dates=["time"], index_col="time")
        d = d[d.index < end]
        for k in frames:
            frames[k][t] = d[k]
    px = {k: pd.DataFrame(v).sort_index() for k, v in frames.items()}
    m = pd.read_csv(market_path, parse_dates=["time"], index_col="time")["close"]
    return px, m.reindex(px["close"].index).ffill()


def historical_universe(px, size=75, months=4, min_presence=0.9) -> pd.DataFrame:
    """Universo de cada época, imitando o critério de liquidez do Ibovespa: em cada troca
    de carteira (1º pregão de jan, mai e set), as `size` empresas mais negociadas (volume
    financeiro médio) nos `months` meses anteriores, negociadas em >= 90% dos pregões, uma
    ação por empresa (a mais negociada). Usa só dados até a véspera da troca."""
    value = (px["close"] * px["volume"]).fillna(0.0)
    dates = value.index
    rebal = [d for d, prev in zip(dates[1:], dates[:-1])
             if d.month in (1, 5, 9) and d.month != prev.month]
    elig = pd.DataFrame(False, index=dates, columns=value.columns)
    for i, r in enumerate(rebal):
        win = value[(dates < r) & (dates >= r - pd.DateOffset(months=months))]
        if len(win) < 40:
            continue
        ok = (win > 0).mean() >= min_presence
        avg = win.mean()[ok]
        best = avg.groupby(avg.index.str[:4]).idxmax()          # uma por empresa
        top = avg[best.values].sort_values(ascending=False).index[:size]
        until = rebal[i + 1] if i + 1 < len(rebal) else dates[-1] + pd.Timedelta(days=1)
        elig.loc[(dates >= r) & (dates < until), top] = True
    return elig


def run(px, mkt, p: Params, start, end) -> pd.DataFrame:
    o, h, l, c = px["open"], px["high"], px["low"], px["close"]
    tr = pd.concat({t: pd.concat([h[t] - l[t], (h[t] - c[t].shift()).abs(),
                                  (l[t] - c[t].shift()).abs()], axis=1).max(axis=1)
                    for t in c}, axis=1)
    atr = tr.rolling(14).mean()
    ma50 = c.rolling(50).mean()
    mom = c / c.shift(p.lookback) - 1
    mkt_mom = mkt / mkt.shift(p.lookback) - 1
    regime_ok = mkt > mkt.rolling(200).mean()
    dates = c.index[(c.index >= start) & (c.index < end)]
    iso = dates.isocalendar()
    week = pd.Series(iso["year"].astype(int).to_numpy() * 100 + iso["week"].astype(int).to_numpy(),
                     index=dates)
    rebalance = (week != week.shift(-1)).fillna(True).astype(bool)  # último pregão da semana

    pos: dict[str, dict] = {}
    pending_buy, pending_sell = [], set()
    trades = []

    def close_pos(t, day, price, reason):
        q = pos.pop(t)
        pnl = q["qty"] * (price - q["entry"]) - COST_SIDE * q["qty"] * (price + q["entry"])
        trades.append(dict(ticker=t, entry_date=q["date"], exit_date=day, entry=q["entry"],
                           exit=price, qty=q["qty"], pnl=pnl, reason=reason))

    for day in dates:
        # 1. ordens na abertura
        for t in list(pending_sell):
            if t in pos and np.isfinite(o.at[day, t]):
                close_pos(t, day, o.at[day, t], "rotação")
        pending_sell = set()
        for t in pending_buy:
            price = o.at[day, t]
            if t in pos or not np.isfinite(price) or not np.isfinite(atr.at[day, t]):
                continue
            cash = CAPITAL - sum(q["qty"] * q["entry"] for q in pos.values())
            risk_sh = p.stop_atr * atr.at[day, t]
            qty = int(CAPITAL / p.n // (price * LOT) * LOT)
            qty = min(qty, int(p.max_risk * CAPITAL / risk_sh // LOT * LOT))
            if qty == 0 and LOT * risk_sh <= p.max_risk * CAPITAL:
                qty = LOT
            while qty > 0 and qty * price > cash:
                qty -= LOT
            if qty > 0:
                pos[t] = dict(qty=qty, entry=price, date=day, stop=price - risk_sh,
                              high_close=price, atr=atr.at[day, t])
        pending_buy = []
        # 2. stops durante o dia
        for t in list(pos):
            q = pos[t]
            if not np.isfinite(l.at[day, t]):
                continue
            if o.at[day, t] <= q["stop"]:
                close_pos(t, day, o.at[day, t], "stop")
            elif l.at[day, t] <= q["stop"]:
                close_pos(t, day, q["stop"], "stop")
        # 3. fechamento: stop móvel
        for t, q in pos.items():
            if np.isfinite(c.at[day, t]):
                q["high_close"] = max(q["high_close"], c.at[day, t])
                q["stop"] = max(q["stop"], q["high_close"] - p.stop_atr * atr.at[day, t])
        # 4. rotação semanal
        if rebalance.at[day]:
            ok = (c.loc[day] > ma50.loc[day]) & (mom.loc[day] > mkt_mom.at[day])
            if "elig" in px:
                ok &= px["elig"].loc[day]
            rank = mom.loc[day].where(ok).dropna().sort_values(ascending=False)
            keep = set(rank.index[: 2 * p.n])
            for t in pos:
                if t not in keep:
                    pending_sell.add(t)
            if not p.regime or regime_ok.at[day]:
                held = [t for t in pos if t not in pending_sell]
                slots = p.n - len(held)
                pending_buy = [t for t in rank.index if t not in pos][:max(slots, 0)]
    last = dates[-1]
    for t in list(pos):
        close_pos(t, last, c.at[last, t], "em aberto")
    return pd.DataFrame(trades)


def stats(tr: pd.DataFrame, a, b) -> dict:
    t = tr[(tr["entry_date"] >= a) & (tr["entry_date"] < b)] if len(tr) else tr
    years = (b - a).days / 365.25
    if t.empty:
        return {"R$/ano": 0.0, "dd": 0.0, "ops": 0, "acerto": np.nan, "anos": {}, "sem": 0.0}
    eq = t.sort_values("exit_date")["pnl"].cumsum()
    hit = (t["entry_date"] < SHOCK) & (t["exit_date"] >= SHOCK)
    return {"R$/ano": t["pnl"].sum() / years, "dd": float((eq.cummax().clip(lower=0) - eq).max()),
            "ops": len(t), "acerto": (t["pnl"] > 0).mean(),
            "anos": t.groupby(t["entry_date"].dt.year)["pnl"].sum().to_dict(),
            "sem": t.loc[~hit, "pnl"].sum() / years}


def brl(x):
    return f"R$ {x:+,.0f}".replace(",", ".")


def yrs(d):
    return ", ".join(f"{y}: {brl(v)}" for y, v in d.items())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="dados/picking")
    ap.add_argument("--market", default="dados/bova11_d1.csv")
    ap.add_argument("--start", default="2022-06-01")
    ap.add_argument("--split", default="2025-01-01")
    ap.add_argument("--universo", choices=("atual", "historico"), default="atual",
                    help="atual: carteira de hoje (viés de sobrevivência); historico: "
                         "universo de cada época pelo critério de liquidez (dados/acoes_d1)")
    ap.add_argument("--out")
    args = ap.parse_args()
    start, split = pd.Timestamp(args.start), pd.Timestamp(args.split)
    end = pd.Timestamp.today().normalize()
    if args.universo == "historico":
        data = args.data if args.data != "dados/picking" else "dados/acoes_d1"
        px, mkt = load(data, args.market, end, pattern="*.csv.gz")
        elig = historical_universe(px)
        keep = elig.columns[elig.any()]
        px = {k: v[keep] for k, v in px.items()}
        px["elig"] = elig[keep]
        print(f"universo histórico: {len(keep)} ações passaram pelo universo", flush=True)
    else:
        px, mkt = load(args.data, args.market, end)

    grid = [Params(lb, n, k, rg) for lb, n, k, rg in
            itertools.product((60, 120), (3, 4), (2.5, 3.5), (False, True))]
    rows = []
    for p in grid:
        tr = run(px, mkt, p, start, end)
        rows.append((p, tr, stats(tr, start, split), stats(tr, split, end)))
        print(p.name(), "ok", flush=True)
    rows.sort(key=lambda r: r[2]["R$/ano"], reverse=True)

    def bh(series, a, b):
        s = series.loc[a:b - pd.Timedelta(days=1)].dropna()
        return CAPITAL * (s.iloc[-1] / s.iloc[0] - 1) / ((b - a).days / 365.25)

    c = px["close"]

    def bh_universe(a, b):
        d = c.loc[a:b - pd.Timedelta(days=1)]
        cols = px["elig"].loc[d.index[0]] if "elig" in px else pd.Series(True, index=c.columns)
        d = d.loc[:, cols[cols].index]
        last = d.ffill().iloc[-1]                     # quem saiu da bolsa: último preço
        return CAPITAL * (last / d.iloc[0] - 1).mean() / ((b - a).days / 365.25)

    bh74 = {"e": bh_universe(start, split), "f": bh_universe(split, end)}
    bova = {"e": bh(mkt, start, split), "f": bh(mkt, split, end)}
    bova_years = {y: CAPITAL * (g.iloc[-1] / g.iloc[0] - 1)
                  for y, g in mkt.loc[start:end].groupby(mkt.loc[start:end].index.year)}

    L = ["# Rotação semanal por força relativa (só compra)\n",
         f"Escolha: {start:%d/%m/%Y} a {split - pd.Timedelta(days=1):%d/%m/%Y}. Fora da amostra: "
         f"{split:%d/%m/%Y} a {end - pd.Timedelta(days=1):%d/%m/%Y}. Valores em R$ por ano na "
         "carteira de R$ 10 mil. Ordenado pelo resultado no período de escolha.\n",
         f"Comparação, comprar e segurar: BOVA11 {brl(bova['e'])}/ano na escolha e "
         f"**{brl(bova['f'])}/ano** Fora da amostra (por ano: {yrs(bova_years)}); "
         f"as ações do universo no início de cada período, peso igual "
         f"({'universo histórico' if 'elig' in px else 'carteira atual, com viés de sobrevivência'}): "
         f"{brl(bh74['e'])} e {brl(bh74['f'])}.\n",
         "| # | variante | escolha R$/ano | escolha por ano | escolha pior queda | FA R$/ano | "
         "FA por ano | FA sem 26/10 | FA pior queda | FA operações | FA acerto |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, (p, tr, si, so) in enumerate(rows, 1):
        L.append(f"| {i} | {p.name()} | {brl(si['R$/ano'])} | {yrs(si['anos'])} | "
                 f"R$ {si['dd']:,.0f} | **{brl(so['R$/ano'])}** | {yrs(so['anos'])} | "
                 f"{brl(so['sem'])} | R$ {so['dd']:,.0f} | {so['ops']} | {so['acerto']:.0%} |"
                 .replace(",", ".").replace(". 2", ", 2"))
    best = rows[0]
    L.append(f"\nVariante escolhida pelo período de escolha: **{best[0].name()}**.")
    tr = best[1]
    L.append("\nSaídas da escolhida (todo o período): " + ", ".join(
        f"{k}: {v}" for k, v in tr["reason"].value_counts().items()))
    text = "\n".join(L) + "\n"
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n" + __doc__, encoding="utf-8")


if __name__ == "__main__":
    main()
