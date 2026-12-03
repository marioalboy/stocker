"""Estudo das saídas do stock picking (day trade): stop móvel e alvo (stop gain), nas
barras M5 do histórico do MT5.

Entrada: a regra do robô ao vivo (src/stocker/picking/rules.py, versão 2), avaliada a cada
barra M5 fechada das 10:25 às 11:55 (o robô varre das 10:30 às 12:00), SEM o ponto de
notícia, que não existe no histórico: pontuação técnica máxima 9. Compra na abertura da
barra seguinte ao sinal (o robô compra a mercado no fechamento dela); stop inicial na
mínima da faixa de abertura (10:00-10:15), no máximo 3% abaixo do preço; zera às 16:30.

Saídas comparadas (todas zeram às 16:30 se o stop não for atingido):
- fixo: o stop inicial o dia todo, sem alvo (o robô hoje);
--saidas movel:
- empate +X%: quando a máxima atinge entrada x (1 + X), o stop sobe para a entrada;
- empate 1R: idem quando o ganho chega ao risco inicial (R = entrada - stop inicial);
- móvel X%: stop = maior máxima desde a entrada x (1 - X), nunca desce;
- móvel kR: stop = maior máxima desde a entrada - k x R, nunca desce;
- mínima N barras: stop = menor mínima das últimas N barras fechadas, nunca desce.
--saidas alvo (stop fixo mais uma ordem limitada de venda no alvo, desde a entrada):
- alvo +X%: vende em entrada x (1 + X);
- alvo kR: vende em entrada + k x R.
Alvo atingido quando a máxima chega nele; abertura acima do alvo vende na abertura. Se
stop e alvo cabem na mesma barra, conta o stop (conservador).
O stop novo é calculado no fechamento de cada barra e vale a partir da barra seguinte (o
robô alteraria o S/L da posição depois de cada barra fechada). Stop atingido: sai no
stop, ou na abertura se a barra abrir abaixo dele (salto). Preços do stop arredondados
para baixo no centavo.

Dois resultados:
1. Por operação, sem limite de capital: o primeiro sinal de cada ação no dia.
2. Carteira como a do robô: R$ 10 mil, até R$ 5 mil por ação em lotes de 100 (1 lote se
   a ação for cara e couber), risco até o stop <= R$ 200, sinais da mesma barra pela
   maior pontuação (empate: força relativa); a ação sem capital segue concorrendo nas
   barras seguintes até 12:00; o capital de uma posição encerrada volta a ficar livre.
   Sem a parada de R$ 300 no dia.
Custo 0,05% ida e volta, sem IR. Escolha da regra só no período de escolha; o período
fora da amostra serve para conferir.

Vieses: o universo é a carteira ATUAL do Ibovespa (sobrevivência) e as barras não são
ajustadas por proventos. Serve para comparar as saídas entre si, não como promessa de
resultado.

Uso:
    python scripts/estudo_picking_saidas.py --saidas movel [--min-score 8] [--out docs/picking/stop_movel.md]
    python scripts/estudo_picking_saidas.py --saidas alvo [--min-score 8] [--out docs/picking/stop_gain.md]
"""
from __future__ import annotations

import argparse
import math
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from stocker.picking.rules import cap_by_risk, position_size

COST = 0.0005
OPEN_MIN = 10 * 60            # 10:00
RANGE_END = OPEN_MIN + 15     # faixa: 10:00-10:15
FIRST_EVAL = 10 * 60 + 25     # a varredura das 10:30 vê a barra das 10:25
LAST_EVAL = 11 * 60 + 55      # a das 12:00 vê a das 11:55
FLATTEN = 16 * 60 + 30
MAX_STOP = 0.03
BUDGET, TOTAL, LOT, MAX_RISK = 5000.0, 10000.0, 100, 200.0

# nome -> (tipo, parâmetro), por grupo de saídas (--saidas)
GROUPS = {"movel": {
    "fixo (atual)": ("fixo", None),
    "empate +0,5%": ("empate_pct", 0.005),
    "empate +1%": ("empate_pct", 0.01),
    "empate +1,5%": ("empate_pct", 0.015),
    "empate 1R": ("empate_r", 1.0),
    "móvel 0,5%": ("movel_pct", 0.005),
    "móvel 1%": ("movel_pct", 0.01),
    "móvel 1,5%": ("movel_pct", 0.015),
    "móvel 2%": ("movel_pct", 0.02),
    "móvel 1R": ("movel_r", 1.0),
    "móvel 1,5R": ("movel_r", 1.5),
    "mínima 3 barras": ("minima", 3),
    "mínima 6 barras": ("minima", 6),
}, "alvo": {
    "sem alvo (atual)": ("fixo", None),
    "alvo +0,5%": ("alvo_pct", 0.005),
    "alvo +1%": ("alvo_pct", 0.01),
    "alvo +1,5%": ("alvo_pct", 0.015),
    "alvo +2%": ("alvo_pct", 0.02),
    "alvo +3%": ("alvo_pct", 0.03),
    "alvo 1R": ("alvo_r", 1.0),
    "alvo 1,5R": ("alvo_r", 1.5),
    "alvo 2R": ("alvo_r", 2.0),
    "alvo 3R": ("alvo_r", 3.0),
}}
TITLES = {"movel": "Stop móvel", "alvo": "Alvo (stop gain)"}
VARIANTS = GROUPS["movel"]


# -- sinais (a regra do robô, vetorizada) ---------------------------------------------

def daily_table(d1: pd.DataFrame) -> pd.DataFrame:
    """Contexto conhecido antes do pregão, indexado pela linha D1 do último dia anterior."""
    c = d1["close"]
    ma50 = c.rolling(50).mean()
    return pd.DataFrame({
        "n": np.arange(1, len(d1) + 1), "prev_close": c, "ma50": ma50,
        "ma50_before": ma50.shift(10), "ret60": c / c.shift(60) - 1,
        "resistance": d1["high"].rolling(120, min_periods=1).max(),
    }, index=d1.index)


def market_ret60(mkt: pd.DataFrame, days: pd.DatetimeIndex) -> pd.Series:
    c = mkt["close"]
    ret = c / c.shift(60) - 1
    pos = c.index.searchsorted(days) - 1  # último pregão anterior
    vals = [ret.iloc[p] if p >= 60 else np.nan for p in pos]
    return pd.Series(vals, index=days)


def evaluate_stock(m5: pd.DataFrame, d1: pd.DataFrame, mret: pd.Series) -> pd.DataFrame:
    """Avaliação de cada barra M5 da janela de entrada: bloqueio e pontuação técnica."""
    df = m5.copy()
    df["date"] = df.index.normalize()
    mins = df.index.hour * 60 + df.index.minute
    df["mins"] = mins
    g = df.groupby("date")
    in_or = (mins >= OPEN_MIN) & (mins < RANGE_END)
    orb = df[in_or].groupby("date").agg(orh=("high", "max"), orl=("low", "min"),
                                        orv=("volume", "sum"))
    orb["orv_med"] = orb["orv"].rolling(20, min_periods=5).median().shift(1)
    df = df.join(orb, on="date")

    df["day_open"] = g["open"].transform("first")
    df["hi"] = g["high"].cummax()
    df["lo"] = g["low"].cummin()
    typ = (df["high"] + df["low"] + df["close"]) / 3
    cv = (typ * df["volume"]).groupby(df["date"]).cumsum()
    vol = df["volume"].groupby(df["date"]).cumsum()
    df["vwap"] = np.where(vol > 0, cv / vol.where(vol > 0), df["close"])

    dt = daily_table(d1)
    days = pd.DatetimeIndex(df["date"].unique())
    pos = d1.index.searchsorted(days) - 1
    ctx = pd.DataFrame([dt.iloc[p].to_dict() if p >= 0 else {} for p in pos], index=days)
    ctx["mret"] = mret.reindex(days).to_numpy()
    df = df.join(ctx, on="date")

    w = df[(df["mins"] >= FIRST_EVAL) & (df["mins"] <= LAST_EVAL) & df["orh"].notna()
           & (df["n"] >= 61)].copy()
    price, stop = w["close"], w["orl"]
    trend = (w["prev_close"] > w["ma50"]) & (w["ma50"] > w["ma50_before"])
    ok = trend & (price > w["orh"]) & ((price - stop) / price <= MAX_STOP)
    rs = w["ret60"] - w["mret"]
    gap = w["day_open"] / w["prev_close"] - 1
    score = (
        np.where(w["mret"].notna() & (rs > 0), 3, 0)
        + ((price >= w["resistance"]) | (w["resistance"] - price >= 2 * (price - stop)))
        + (w["orv_med"].notna() & (w["orv_med"] > 0) & (w["orv"] >= 1.5 * w["orv_med"]))
        + (price > w["vwap"])
        + (price > w["day_open"])
        + gap.between(-0.01, 0.03)
        + ((w["hi"] > w["lo"]) & ((price - w["lo"]) / (w["hi"] - w["lo"]) >= 2 / 3))
    )
    w["ok"], w["score"] = ok, score.astype(int)
    w["rs"] = rs.fillna(0.0)
    return w[["date", "mins", "close", "orl", "ok", "score", "rs"]]


def check_against_robot(data, mkt, n=300, seed=1) -> int:
    """Confere a avaliação vetorizada com rules.evaluate numa amostra de barras."""
    from stocker.picking.rules import daily_context, evaluate, opening_range

    rng = np.random.default_rng(seed)
    tickers = list(data)
    diffs = 0
    for _ in range(n):
        t = tickers[rng.integers(len(tickers))]
        m5, d1, ev = data[t]
        row = ev.iloc[rng.integers(len(ev))]
        bar_time = row.name
        day = bar_time.normalize()
        today = m5[(m5.index.normalize() == day) & (m5.index <= bar_time)]
        orr = opening_range(today, time(10, 0), 15)
        ctx = daily_context(d1, m5[m5.index < day], day.date(), time(10, 0), 15)
        m = mkt[mkt.index < day]["close"]
        mret = float(m.iloc[-1] / m.iloc[-61] - 1) if len(m) > 60 else None
        e = evaluate(today, orr, ctx, mret, "neutra", "baixa")
        same = (e.block is None) == bool(row["ok"]) and (e.block or e.score == row["score"])
        if not same:
            diffs += 1
            print(f"  diferença {t} {bar_time}: robô {e.block or e.score} x estudo "
                  f"{'ok' if row['ok'] else 'bloq'} {row['score']}")
    return diffs


# -- saídas ---------------------------------------------------------------------------

def floor_cent(x: float) -> float:
    return math.floor(x * 100 + 1e-9) / 100


def simulate_exit(o, h, low, times, entry, stop0, kind, param):
    """Barras do dia a partir da de entrada (arrays). Devolve (preço, índice, motivo)."""
    r = entry - stop0
    stop, top = stop0, -np.inf
    target = entry * (1 + param) if kind == "alvo_pct" else \
        entry + param * r if kind == "alvo_r" else np.inf
    for i in range(len(o)):
        if times[i] >= FLATTEN:
            return o[i], i, "zeragem"
        if low[i] <= stop:
            return min(o[i], stop), i, "stop" if stop < entry else "stop móvel"
        if h[i] >= target:
            return max(o[i], target), i, "alvo"
        top = max(top, h[i])
        if kind == "empate_pct":
            cand = entry if top >= entry * (1 + param) else stop
        elif kind == "empate_r":
            cand = entry if top - entry >= param * r else stop
        elif kind == "movel_pct":
            cand = floor_cent(top * (1 - param))
        elif kind == "movel_r":
            cand = floor_cent(top - param * r)
        elif kind == "minima":
            cand = low[max(0, i - param + 1):i + 1].min() if i + 1 >= param else stop
        else:
            cand = stop
        stop = max(stop, cand)
    return None  # o dia acabou antes da zeragem (dado incompleto)


class Trades:
    """Resultado de entrar em (ação, barra de sinal) com cada saída, calculado sob demanda."""

    def __init__(self, data):
        self.data = data
        self.days = {}
        self.cache = {}

    def _day(self, t, day):
        key = (t, day)
        if key not in self.days:
            m5 = self.data[t][0]
            a, b = m5.index.searchsorted(day), m5.index.searchsorted(day + pd.Timedelta(days=1))
            d = m5.iloc[a:b]
            mins = (d.index.hour * 60 + d.index.minute).to_numpy()
            self.days[key] = (d.index, d["open"].to_numpy(), d["high"].to_numpy(),
                              d["low"].to_numpy(), mins)
        return self.days[key]

    def get(self, t, bar_time, stop0, variant):
        key = (t, bar_time, variant)
        if key in self.cache:
            return self.cache[key]
        idx, o, h, low, mins = self._day(t, bar_time.normalize())
        k = idx.searchsorted(bar_time) + 1
        res = None
        if k < len(o) and mins[k] < FLATTEN:
            entry = o[k]
            kind, param = VARIANTS[variant]
            out = simulate_exit(o[k:], h[k:], low[k:], mins[k:], entry, stop0, kind, param)
            if out is not None and entry > stop0:
                price, j, reason = out
                res = dict(entry_time=idx[k], entry=entry, exit_time=idx[k + j], exit=price,
                           reason=reason, stop0=stop0,
                           ret=price / entry - 1 - COST, r=(price - entry - COST * entry) / (entry - stop0))
        self.cache[key] = res
        return res


# -- carteira -------------------------------------------------------------------------

def portfolio(signals: pd.DataFrame, trades: Trades, variant: str) -> pd.DataFrame:
    """Simula a carteira do robô dia a dia. signals: barras com ok e score >= mínimo."""
    out = []
    for day, sd in signals.groupby("date", sort=True):
        open_pos = []  # (exit_time, exposição)
        bought = set()
        for bar_time, cands in sd.groupby(level=0, sort=True):
            # a posição que saiu numa barra já fechada (até a do sinal) libera o capital
            open_pos = [p for p in open_pos if p[0] > bar_time]
            cands = cands.sort_values(["score", "rs", "ticker"], ascending=[False, False, True])
            for _, c in cands.iterrows():
                if c["ticker"] in bought:
                    continue
                available = TOTAL - sum(p[1] for p in open_pos)
                qty = position_size(c["close"], LOT, BUDGET, available)
                qty = cap_by_risk(qty, c["close"], c["orl"], LOT, MAX_RISK)
                if qty < LOT:
                    continue  # segue concorrendo nas próximas barras
                tr = trades.get(c["ticker"], bar_time, c["orl"], variant)
                if tr is None:
                    continue
                bought.add(c["ticker"])
                open_pos.append((tr["exit_time"], tr["entry"] * qty))
                pnl = (tr["exit"] - tr["entry"]) * qty - COST * tr["entry"] * qty
                out.append(dict(tr, ticker=c["ticker"], qty=qty, pnl=pnl))
    return pd.DataFrame(out)


# -- relatório ------------------------------------------------------------------------

def per_trade_stats(tr: pd.DataFrame) -> dict:
    if tr.empty:
        return dict(ops=0)
    gains, losses = tr.loc[tr["ret"] > 0, "ret"].sum(), -tr.loc[tr["ret"] < 0, "ret"].sum()
    return dict(ops=len(tr), acerto=(tr["ret"] > 0).mean(), ret_medio=tr["ret"].mean(),
                r_medio=tr["r"].mean(), pf=gains / losses if losses else np.inf,
                no_stop=tr["reason"].str.startswith("stop").mean(),
                no_alvo=(tr["reason"] == "alvo").mean())


def portfolio_stats(pf: pd.DataFrame, n_days: int) -> dict:
    if pf.empty:
        return dict(ops=0, total=0.0, por_ano=0.0, max_dd=0.0, acerto=np.nan)
    daily = pf.groupby(pf["entry_time"].dt.normalize())["pnl"].sum()
    eq = daily.cumsum()
    dd = (eq - eq.cummax().clip(lower=0)).min()
    return dict(ops=len(pf), acerto=(pf["pnl"] > 0).mean(), total=pf["pnl"].sum(),
                por_ano=pf["pnl"].sum() / n_days * 250, max_dd=dd)


def money(x):
    return f"R$ {x:+,.0f}".replace(",", ".")


def pct(x, d=2):
    return f"{x:+.{d}%}".replace(".", ",")


def table(rows: list[dict], cols: list[tuple[str, str, callable]]) -> str:
    head = "| " + " | ".join(c[0] for c in cols) + " |"
    sep = "|" + "---|" * len(cols)
    body = ["| " + " | ".join(f(r[k]) if k in r and not (isinstance(r[k], float) and np.isnan(r[k]))
                              else "" for _, k, f in cols) + " |" for r in rows]
    return "\n".join([head, sep, *body])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--saidas", choices=GROUPS, default="movel",
                    help="grupo de saídas: stop móvel ou alvo (stop gain)")
    ap.add_argument("--data", default="dados/picking")
    ap.add_argument("--market", default="dados/bova11_d1.csv")
    ap.add_argument("--min-score", type=int, nargs="+", default=[8, 7],
                    help="pontuação técnica mínima (sem notícia, máximo 9); a primeira é a principal")
    ap.add_argument("--start", default="2022-07-01", help="depois do aquecimento das médias")
    ap.add_argument("--split", default="2025-01-01", help="início do período fora da amostra")
    ap.add_argument("--end", default=None, help="exclusivo (padrão: hoje)")
    ap.add_argument("--check", type=int, default=300, help="barras conferidas com rules.evaluate")
    ap.add_argument("--out", help="relatório em Markdown")
    args = ap.parse_args()
    global VARIANTS
    VARIANTS = GROUPS[args.saidas]
    start, split = pd.Timestamp(args.start), pd.Timestamp(args.split)
    end = pd.Timestamp(args.end) if args.end else pd.Timestamp.today().normalize()

    mkt = pd.read_csv(args.market, parse_dates=["time"], index_col="time")
    data = {}
    for f in sorted(Path(args.data).glob("*_m5.csv.gz")):
        t = f.name.split("_")[0]
        m5 = pd.read_csv(f, parse_dates=["time"], index_col="time")
        d1 = pd.read_csv(f.with_name(f"{t}_d1.csv.gz"), parse_dates=["time"], index_col="time")
        m5, d1 = m5[m5.index < end], d1[d1.index < end]
        mret = market_ret60(mkt, pd.DatetimeIndex(m5.index.normalize().unique()))
        data[t] = (m5, d1, evaluate_stock(m5, d1, mret))
    print(f"{len(data)} ações carregadas", flush=True)

    diffs = check_against_robot(data, mkt, args.check) if args.check else 0
    print(f"conferência com rules.evaluate: {args.check - diffs} de {args.check} iguais", flush=True)

    allbars = pd.concat([ev.assign(ticker=t) for t, (_, _, ev) in data.items()])
    allbars = allbars[(allbars.index >= start) & (allbars.index < end)]
    n_days = {"escolha": allbars.loc[allbars.index < split, "date"].nunique(),
              "fora": allbars.loc[allbars.index >= split, "date"].nunique()}
    trades = Trades(data)
    periods = {"escolha": (start, split), "fora": (split, end)}

    sections = []
    for ms in args.min_score:
        sig = allbars[allbars["ok"] & (allbars["score"] >= ms)]
        first = sig[~sig.duplicated(["ticker", "date"])]
        print(f"pontuação >= {ms}: {len(first)} sinais (ação-dia)", flush=True)
        rows_t, rows_p = [], []
        for v in VARIANTS:
            tr = [trades.get(r.ticker, ts, r.orl, v) for ts, r in zip(first.index, first.itertuples())]
            tr = pd.DataFrame([x for x in tr if x is not None])
            pf = portfolio(sig, trades, v)
            rt, rp = {"saída": v}, {"saída": v}
            for name, (a, b) in periods.items():
                st = per_trade_stats(tr[(tr["entry_time"] >= a) & (tr["entry_time"] < b)])
                sp = portfolio_stats(pf[(pf["entry_time"] >= a) & (pf["entry_time"] < b)]
                                     if not pf.empty else pf, n_days[name])
                rt.update({f"{k}_{name}": x for k, x in st.items()})
                rp.update({f"{k}_{name}": x for k, x in sp.items()})
            rows_t.append(rt)
            rows_p.append(rp)
            print(f"  {v}: ret médio escolha {rt.get('ret_medio_escolha', np.nan):+.3%}, "
                  f"fora {rt.get('ret_medio_fora', np.nan):+.3%}; carteira escolha "
                  f"{money(rp['total_escolha'])}, fora {money(rp['total_fora'])}", flush=True)

        tcols = [("saída", "saída", str)]
        for name, label in (("escolha", "escolha"), ("fora", "fora")):
            tcols += [(f"ops {label}", f"ops_{name}", str),
                      (f"acerto {label}", f"acerto_{name}", lambda x: f"{x:.0%}"),
                      (f"ret médio {label}", f"ret_medio_{name}", lambda x: pct(x, 3)),
                      (f"R médio {label}", f"r_medio_{name}", lambda x: f"{x:+.2f}".replace(".", ",")),
                      (f"PF {label}", f"pf_{name}", lambda x: f"{x:.2f}".replace(".", ",")),
                      (f"saiu no stop {label}", f"no_stop_{name}", lambda x: f"{x:.0%}"),
                      (f"saiu no alvo {label}", f"no_alvo_{name}", lambda x: f"{x:.0%}")]
        pcols = [("saída", "saída", str)]
        for name, label in (("escolha", "escolha"), ("fora", "fora")):
            pcols += [(f"ops {label}", f"ops_{name}", str),
                      (f"acerto {label}", f"acerto_{name}", lambda x: f"{x:.0%}"),
                      (f"total {label}", f"total_{name}", money),
                      (f"R$/ano {label}", f"por_ano_{name}", money),
                      (f"pior queda {label}", f"max_dd_{name}", money)]
        best = max(rows_p, key=lambda r: r["total_escolha"])
        sections.append(
            f"## Pontuação técnica >= {ms} (de 9)\n\n"
            f"{len(first)} sinais (primeiro de cada ação no dia).\n\n"
            f"### Por operação (sem limite de capital)\n\n{table(rows_t, tcols)}\n\n"
            f"### Carteira do robô (R$ 10 mil)\n\n{table(rows_p, pcols)}\n\n"
            f"Melhor no período de escolha (carteira): **{best['saída']}** "
            f"({money(best['total_escolha'])}); fora da amostra: {money(best['total_fora'])}.\n")

    text = (f"# {TITLES[args.saidas]} no stock picking (day trade)\n\n"
            f"{len(data)} ações, escolha {start:%d/%m/%Y} a {split - pd.Timedelta(days=1):%d/%m/%Y} "
            f"({n_days['escolha']} pregões), fora da amostra {split:%d/%m/%Y} a "
            f"{allbars.index.max():%d/%m/%Y} ({n_days['fora']} pregões). Custo 0,05% ida e "
            f"volta, sem IR. Conferência da regra de entrada com `rules.evaluate`: "
            f"{args.check - diffs} de {args.check} barras iguais.\n\n"
            + "\n".join(sections) + "\n## Método\n\n" + __doc__)
    print("\n" + text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
