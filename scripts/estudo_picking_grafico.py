"""Estudo do score de gráfico do stock picking, sem notícias, no histórico do MT5.

Entrada: primeira barra M5 do dia (até 12:00) em que todos os critérios do gráfico
valem; compra na abertura da barra seguinte; stop na mínima da faixa de abertura (15
primeiros minutos); não entra se o stop passar de 3% do preço.
Saída: zeragem às 16:30, ou (variantes "carrega") segue nos dias seguintes se fechou o
dia no lucro, com stop móvel em (maior fechamento - k x ATR diário) e prazo máximo.
Carteira: R$ 10 mil, até R$ 5 mil por posição em lotes de 100 (1 lote se a ação for
cara e couber), sinais tratados por ordem de chegada; custo 0,05% ida e volta.

Viés: o universo é a carteira ATUAL do Ibovespa (sobrevivência) e as barras não são
ajustadas por proventos. Serve para comparar regras entre si.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

COST = 0.0005
MIN = pd.Timedelta(minutes=1)


# -- dados ---------------------------------------------------------------------------

def daily_features(d1: pd.DataFrame) -> pd.DataFrame:
    c, h, l = d1["close"], d1["high"], d1["low"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    f = pd.DataFrame({"prev_close": c, "ma20": c.rolling(20).mean(),
                      "ma50": c.rolling(50).mean(), "atr": tr.rolling(14).mean(),
                      "ret5": c.pct_change(5), "ret20": c.pct_change(20),
                      "hh20": h.rolling(20).max()})
    f["ext"] = (c - f["ma20"]) / f["atr"]
    return f.shift(1)  # conhecido antes do pregão do dia


def intraday(m5: pd.DataFrame, feat: pd.DataFrame) -> pd.DataFrame:
    df = m5.copy()
    df["date"] = df.index.normalize()
    ts = df.index.to_series()
    t0 = ts.groupby(df["date"]).transform("min")
    off = ts - t0
    in_or = off < pd.Timedelta(minutes=15)
    g = df.groupby("date")
    df["orh"] = df["high"].where(in_or).groupby(df["date"]).transform("max")
    df["orl"] = df["low"].where(in_or).groupby(df["date"]).transform("min")
    df["orn"] = in_or.groupby(df["date"]).transform("sum")
    orv = df["volume"].where(in_or).groupby(df["date"]).transform("sum")
    orv_day = orv.groupby(df["date"]).first()
    df["relvol"] = orv / df["date"].map(orv_day.rolling(20).mean().shift(1))
    typ = (df["high"] + df["low"] + df["close"]) / 3
    df["vwap"] = (typ * df["volume"]).groupby(df["date"]).cumsum() / \
        df["volume"].groupby(df["date"]).cumsum()
    df["above"] = df["close"] > df["orh"]
    df["above_prev"] = df["above"].groupby(df["date"]).shift(1, fill_value=False)
    mins = df.index.hour * 60 + df.index.minute
    df["window"] = (off >= pd.Timedelta(minutes=15)).to_numpy() & (mins < 12 * 60)
    df["mins"] = mins
    day_open = g["open"].transform("first")
    df = df.join(feat, on="date")
    df["gap"] = day_open / df["prev_close"] - 1
    return df


# -- regras --------------------------------------------------------------------------

FILTERS = {
    "confirma": lambda d: d["above_prev"],                   # 2 fechamentos acima da faixa
    "vwap": lambda d: d["close"] > d["vwap"],
    "volume": lambda d: d["relvol"] >= 1.5,                  # faixa com 1,5x o volume usual
    "tendencia": lambda d: (d["prev_close"] > d["ma20"]) & (d["ma20"] > d["ma50"]),
    "nao_esticada": lambda d: d["ext"] <= 2.0,              # até 2 ATR acima da MM20
    "gap": lambda d: d["gap"].between(-0.01, 0.03),
}


def base_signal(d):
    return d["window"] & d["above"] & (d["close"] > d["prev_close"]) & (d["orn"] >= 2)


@dataclass
class Variant:
    name: str
    filters: tuple[str, ...] = ()
    carry: bool = False
    trail_atr: float = 1.5
    max_days: int = 10
    thermo_min: float | None = None   # não compra se o WIN às 09:40 variou menos que isso
    thermo_exit: float | None = None  # vende carregadas na abertura se variou menos que isso


def simulate_stock(ticker, df, d1, v: Variant, market: pd.Series | None = None) -> list[dict]:
    """`market`: variação do WIN às 09:40 sobre o fechamento anterior, por data."""
    cond = base_signal(df)
    for f in v.filters:
        cond &= FILTERS[f](df).fillna(False).astype(bool)
    if v.thermo_min is not None:
        t = df["date"].map(market)
        cond &= (t >= v.thermo_min).fillna(True).to_numpy()  # sem dado: não bloqueia
    pos = np.flatnonzero(cond.to_numpy())
    if len(pos) == 0:
        return []
    dates = df["date"].to_numpy()
    first = pd.Series(pos, index=dates[pos]).groupby(level=0).first().to_numpy()
    o, l, c = (df[k].to_numpy() for k in ("open", "low", "close"))
    mins, orl, atr = df["mins"].to_numpy(), df["orl"].to_numpy(), df["atr"].to_numpy()
    idx = df.index
    d1o, d1l, d1c = d1["open"].to_numpy(), d1["low"].to_numpy(), d1["close"].to_numpy()
    d1pos = {d: i for i, d in enumerate(d1.index)}
    trades = []
    n = len(df)
    for p in first:
        e = p + 1
        if e >= n or dates[e] != dates[p]:
            continue
        entry, stop = o[e], orl[p]
        if not entry > stop or (entry - stop) / entry > 0.03:
            continue
        exit_px = exit_t = None
        reason = "zeragem"
        k = e
        while k < n and dates[k] == dates[p]:
            if mins[k] >= 16 * 60 + 30:
                exit_px, exit_t = o[k], idx[k]
                break
            if l[k] <= stop:
                exit_px, exit_t, reason = min(o[k], stop), idx[k], "stop"
                break
            k += 1
        if exit_px is None:
            exit_px, exit_t = c[k - 1], idx[k - 1]
        days = 0
        day = pd.Timestamp(dates[p])
        if v.carry and reason == "zeragem" and exit_px > entry and day in d1pos:
            # carrega: stop móvel pelo fechamento diário; sai no stop (na abertura, se
            # abrir abaixo dele) ou no fechamento do último dia do prazo
            i = d1pos[day]
            high_close = d1c[i]
            exit_px = d1c[i]
            tstop = max(stop, high_close - v.trail_atr * atr[p])
            reason, exit_day = "prazo", i
            for j in range(i + 1, min(i + 1 + v.max_days, len(d1))):
                days, exit_day = days + 1, j
                if v.thermo_exit is not None and market is not None and \
                        market.get(d1.index[j], 0.0) < v.thermo_exit:
                    exit_px, reason = d1o[j], "termômetro"
                    break
                if d1o[j] <= tstop:
                    exit_px, reason = d1o[j], "stop móvel"
                    break
                if d1l[j] <= tstop:
                    exit_px, reason = tstop, "stop móvel"
                    break
                exit_px = d1c[j]
                high_close = max(high_close, d1c[j])
                tstop = max(tstop, high_close - v.trail_atr * atr[p])
            exit_t = d1.index[exit_day] + pd.Timedelta(hours=17)
        trades.append(dict(ticker=ticker, entry_time=idx[e], exit_time=exit_t, entry=entry,
                           exit=exit_px, ret=exit_px / entry - 1 - COST, reason=reason,
                           days=days))
    return trades


def portfolio(trades: pd.DataFrame, total=10_000, budget=5_000, lot=100) -> pd.DataFrame:
    """Ordem de chegada com o limite de capital (posições abertas pelo preço de entrada)."""
    open_pos: list[tuple[pd.Timestamp, float]] = []
    rows = []
    for t in trades.sort_values(["entry_time", "ticker"]).itertuples():
        open_pos = [(x, v) for x, v in open_pos if x > t.entry_time]
        available = total - sum(v for _, v in open_pos)
        qty = int(min(budget, available) // (t.entry * lot) * lot)
        if qty == 0 and t.entry * lot <= available:
            qty = lot
        if qty == 0:
            continue
        value = qty * t.entry
        open_pos.append((t.exit_time, value))
        rows.append(dict(entry_time=t.entry_time, exit_time=t.exit_time, ticker=t.ticker,
                         value=value, pnl=value * t.ret, ret=t.ret, reason=t.reason))
    return pd.DataFrame(rows)


def summarize(name, trades: pd.DataFrame, pf: pd.DataFrame, n_days: int) -> dict:
    r = trades["ret"]
    wins, losses = r[r > 0], r[r <= 0]
    eq = pf.set_index("exit_time")["pnl"].sort_index().cumsum()
    row = {"variante": name, "sinais": len(trades),
           "sinais/dia": len(trades) / n_days, "ret_medio": r.mean(),
           "acerto": (r > 0).mean(),
           "payoff": wins.mean() / -losses.mean() if len(losses) and len(wins) else np.nan,
           "operadas": len(pf), "max_dd": float((eq.cummax().clip(lower=0) - eq).max())}
    by_year = pf.groupby(pf["entry_time"].dt.year)["pnl"].sum()
    for y, v in by_year.items():
        row[str(y)] = v
    years = (pf["entry_time"].max() - pf["entry_time"].min()).days / 365.25
    row["R$/ano"] = pf["pnl"].sum() / years if years > 0 else np.nan
    return row


VARIANTS = [
    Variant("rompimento (regra atual, sem notícia)"),
    Variant("+ confirma", ("confirma",)),
    Variant("+ vwap", ("vwap",)),
    Variant("+ volume", ("volume",)),
    Variant("+ tendencia", ("tendencia",)),
    Variant("+ nao_esticada", ("nao_esticada",)),
    Variant("+ gap", ("gap",)),
    Variant("tendencia + volume", ("tendencia", "volume")),
    Variant("tendencia + volume + vwap + confirma", ("tendencia", "volume", "vwap", "confirma")),
    Variant("todos os filtros", tuple(FILTERS)),
    Variant("todos, carrega (1,5 ATR, 10 dias)", tuple(FILTERS), carry=True),
    Variant("tendencia + volume, carrega", ("tendencia", "volume"), carry=True),
    Variant("rompimento, carrega", (), carry=True),
    Variant("tendencia + volume, carrega 2,5 ATR 20 dias", ("tendencia", "volume"), carry=True,
            trail_atr=2.5, max_days=20),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="dados/picking")
    ap.add_argument("--start", default="2022-07-01", help="depois do aquecimento das médias")
    ap.add_argument("--end", default=None, help="exclusivo (padrão: hoje, que está incompleto)")
    ap.add_argument("--out", help="relatório em Markdown")
    args = ap.parse_args()
    start = pd.Timestamp(args.start)
    end = pd.Timestamp(args.end) if args.end else pd.Timestamp.today().normalize()

    data = {}
    for f in sorted(Path(args.data).glob("*_m5.csv.gz")):
        t = f.name.split("_")[0]
        m5 = pd.read_csv(f, parse_dates=["time"], index_col="time")
        d1 = pd.read_csv(f.with_name(f"{t}_d1.csv.gz"), parse_dates=["time"], index_col="time")
        m5 = m5[(m5.index < end)]
        data[t] = (intraday(m5, daily_features(d1)), d1[d1.index < end])
    print(f"{len(data)} ações carregadas", flush=True)

    rows, n_days = [], None
    for v in VARIANTS:
        trades = []
        for t, (df, d1) in data.items():
            trades += simulate_stock(t, df, d1, v)
        tr = pd.DataFrame(trades)
        tr = tr[(tr["entry_time"] >= start) & (tr["entry_time"] < end)]
        n_days = n_days or next(iter(data.values()))[0].pipe(
            lambda d: d[(d.index >= start)]["date"].nunique())
        pf = portfolio(tr)
        rows.append(summarize(v.name, tr, pf, n_days))
        print(f"{v.name}: {len(tr)} sinais", flush=True)
    res = pd.DataFrame(rows).set_index("variante")
    years = [c for c in res.columns if c.isdigit()]
    fmt = res.copy()
    fmt["sinais/dia"] = fmt["sinais/dia"].map("{:.1f}".format)
    fmt["ret_medio"] = fmt["ret_medio"].map("{:+.2%}".format)
    fmt["acerto"] = fmt["acerto"].map("{:.0%}".format)
    fmt["payoff"] = fmt["payoff"].map("{:.2f}".format)
    for col in years + ["R$/ano", "max_dd"]:
        fmt[col] = fmt[col].map(lambda x: "" if pd.isna(x) else f"R$ {x:+,.0f}".replace(",", "."))
    fmt["max_dd"] = fmt["max_dd"].str.replace("+", "", regex=False)
    cols = ["sinais", "sinais/dia", "ret_medio", "acerto", "payoff", "operadas"] + years + \
        ["R$/ano", "max_dd"]
    t = fmt[cols].reset_index()
    table = "\n".join(["| " + " | ".join(t.columns) + " |",
                       "|" + "---|" * len(t.columns)]
                      + ["| " + " | ".join(str(x) for x in r) + " |" for r in t.itertuples(index=False)])
    header = (f"# Estudo do score de gráfico (sem notícias)\n\n"
              f"{len(data)} ações (carteira atual do Ibovespa), {start:%d/%m/%Y} a "
              f"{end:%d/%m/%Y} (exclusivo), {n_days} pregões. Resultado da carteira de R$ 10 mil "
              f"por ano (custo 0,05% ida e volta, sem IR). {start.year} é parcial.\n\n")
    text = header + table + "\n"
    print("\n" + text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n" + __doc__, encoding="utf-8")


if __name__ == "__main__":
    main()
