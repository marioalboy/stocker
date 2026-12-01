"""Estudo do score por setups de gráfico diário (só compra), com gestão de risco por R.

Setups (sinal no fechamento do dia t, com dados até t):
  pullback     tendência de alta clara e recuo até a MM20 (mínima tocou a MM20), depois de
               recuar pelo menos 1 ATR da máxima de 10 dias. Stop: mínima de 3 dias - 0,1 ATR.
  consolidacao 15 pregões lateralizados (amplitude <= 3,5 ATR) e fechamento acima da máxima
               da faixa com volume >= 1,5x a média. Stop: mínima da faixa - 0,1 ATR.
  reteste      rompeu a máxima de 20 dias há 2 a 10 pregões e voltou ao patamar rompido
               (mínima até 0,3 ATR acima dele) fechando acima. Stop: min(mínima, patamar) - 0,5 ATR.

Gatilho: ordem de compra acima da máxima do dia do sinal, válida só no dia seguinte
(entra em max(abertura, máxima do sinal)); sem confirmação, não compra.
Saídas testadas: alvo 2R, alvo 3R e stop móvel (maior fechamento - 2,5 ATR), todas com
stop inicial e prazo de 20 pregões. Em barras diárias, se stop e alvo cabem no mesmo
dia, conta o stop (conservador); abertura além do stop/alvo sai na abertura.
Risco: 1% do capital por operação (R$ 100 em R$ 10 mil), lotes de 100; se 1 lote passar de
1%, aceita até 2%; acima disso não opera. Exposição total <= capital (sem alavancagem).
Custo 0,05% ida e volta, sem IR.

Pesos do score: regressão linear do resultado em R sobre os componentes (setups e
contexto), SÓ no período de escolha; coeficientes positivos viram pontos inteiros.
O gatilho (score mínimo) também é escolhido só no período de escolha. Depois tudo é
conferido Fora da amostra.

Viés: universo = carteira ATUAL do Ibovespa; preços sem ajuste por proventos.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

COST = 0.0005
SHOCK = pd.Timestamp("2026-10-26")
CAPITAL = 10_000.0
LOT = 100


# -- indicadores e setups ------------------------------------------------------------

def features(d: pd.DataFrame, mkt: pd.DataFrame) -> pd.DataFrame:
    c, h, l, v = d["close"], d["high"], d["low"], d["volume"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    f = pd.DataFrame(index=d.index)
    f["atr"] = tr.rolling(14).mean()
    f["ma20"], f["ma50"] = c.rolling(20).mean(), c.rolling(50).mean()
    f["slope50"] = f["ma50"] / f["ma50"].shift(10) - 1
    f["relvol"] = v / v.shift(1).rolling(20).mean()
    f["liq"] = (c * v).rolling(20).mean()
    trend = (c > f["ma50"]) & (f["ma20"] > f["ma50"]) & (f["slope50"] > 0)
    f["trend"] = trend

    # 1. pullback na MM20
    f["s_pullback"] = trend & (l <= f["ma20"] + 0.25 * f["atr"]) & \
        (c >= f["ma20"] - 0.5 * f["atr"]) & (h.rolling(10).max() - c >= f["atr"])
    stop_pb = l.rolling(3).min() - 0.1 * f["atr"]

    # 2. rompimento de consolidação
    rng_hi = h.shift(1).rolling(15).max()
    rng_lo = l.shift(1).rolling(15).min()
    f["s_consolidacao"] = ((rng_hi - rng_lo) <= 3.5 * f["atr"].shift(1)) & (c > rng_hi) & \
        (f["relvol"] >= 1.5)
    stop_co = rng_lo - 0.1 * f["atr"]

    # 3. reteste do patamar rompido (máxima de 20 dias)
    hh20 = h.shift(1).rolling(20).max()
    brk = c > hh20
    pos = pd.Series(np.arange(len(d)), index=d.index)
    last_brk = pos.where(brk).ffill().shift(1)       # último rompimento antes de hoje
    level = hh20.where(brk).ffill().shift(1)
    age = pos - last_brk
    f["s_reteste"] = age.between(2, 10) & (l <= level + 0.3 * f["atr"]) & (c >= level) & \
        (c > f["ma50"])
    stop_rt = np.minimum(l, level) - 0.5 * f["atr"]

    # stop do sinal: o do setup (prioridade: reteste, consolidação, pullback)
    f["stop"] = np.where(f["s_reteste"], stop_rt,
                         np.where(f["s_consolidacao"], stop_co, stop_pb))
    f["signal"] = f["s_pullback"] | f["s_consolidacao"] | f["s_reteste"]

    # contexto
    m = mkt.reindex(d.index).ffill()
    f["c_mercado_alta"] = m["close"] > m["close"].rolling(50).mean()
    f["c_forca_relativa"] = (c / c.shift(60)) > (m["close"] / m["close"].shift(60))
    f["c_tendencia_forte"] = f["slope50"] > 0.02
    f["c_volume"] = f["relvol"] >= 1.2
    res = h.rolling(120, min_periods=60).max()
    risk = (h - f["stop"]).clip(lower=1e-9)
    room = ((res - h) / risk).where(res > h * 1.001, np.inf)
    f["c_espaco_2R"] = room >= 2.0                    # resistência a 2R ou mais (ou topo)
    f["c_nao_esticada"] = (c - f["ma20"]) <= 2 * f["atr"]
    return f


COMPONENTS = ["s_pullback", "s_consolidacao", "s_reteste", "c_mercado_alta",
              "c_forca_relativa", "c_tendencia_forte", "c_volume", "c_espaco_2R",
              "c_nao_esticada"]


# -- simulação de cada sinal ---------------------------------------------------------

EXITS = {"alvo 2R": ("target", 2.0), "alvo 3R": ("target", 3.0), "stop móvel": ("trail", 2.5)}


def simulate(ticker, d, f, max_days=20) -> list[dict]:
    o, h, l, c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    atr, stop0 = f["atr"].to_numpy(), f["stop"].to_numpy()
    sig = np.flatnonzero(f["signal"].fillna(False).to_numpy())
    comp = f[COMPONENTS].fillna(False).astype(bool).to_numpy()
    out = []
    n = len(d)
    for t in sig:
        e = t + 1
        if e >= n or not np.isfinite(stop0[t]) or not np.isfinite(atr[t]):
            continue
        trig = h[t] + 0.01
        if h[e] < trig:
            continue                                   # não confirmou: não compra
        entry = max(o[e], trig)
        stop = stop0[t]
        risk = entry - stop
        if risk <= 0 or risk / entry > 0.08:
            continue
        row = dict(ticker=ticker, signal_date=d.index[t], entry_date=d.index[e],
                   entry=entry, stop=stop, risk_pct=risk / entry,
                   **{k: bool(comp[t, i]) for i, k in enumerate(COMPONENTS)})
        for name, (kind, x) in EXITS.items():
            target = entry + x * risk if kind == "target" else np.inf
            s = stop
            hc = c[e]
            exit_px = exit_i = None
            # dia da entrada: só o stop (conservador) ou o alvo se a mínima não violou o stop
            if l[e] <= s:
                exit_px, exit_i = s, e
            elif h[e] >= target:
                exit_px, exit_i = target, e
            else:
                if kind == "trail":
                    s = max(s, c[e] - x * atr[t])
                j = e + 1
                while j < n and j - e <= max_days:
                    if o[j] <= s:
                        exit_px, exit_i = o[j], j
                        break
                    if o[j] >= target:
                        exit_px, exit_i = o[j], j
                        break
                    if l[j] <= s:
                        exit_px, exit_i = s, j
                        break
                    if h[j] >= target:
                        exit_px, exit_i = target, j
                        break
                    if kind == "trail":
                        hc = max(hc, c[j])
                        s = max(s, hc - x * atr[t])
                    j += 1
                if exit_px is None:
                    exit_i = min(j, n - 1) if j < n else n - 1
                    exit_px = c[exit_i]
            r_mult = (exit_px - entry - COST * entry) / risk
            row[f"R|{name}"] = r_mult
            row[f"exit|{name}"] = d.index[exit_i]
            row[f"px|{name}"] = exit_px
        out.append(row)
    return out


# -- carteira ------------------------------------------------------------------------

def portfolio(sig: pd.DataFrame, exit_name: str, risk_pct=0.01, max_risk_pct=0.02,
              capital=CAPITAL) -> pd.DataFrame:
    """Entradas do mesmo dia por ordem de score (maior primeiro); 1 posição por ação."""
    rows, open_pos = [], []   # (exit_date, ticker, value); libera o capital no dia da saída
    sig = sig.sort_values(["entry_date", "score"], ascending=[True, False])
    for t in sig.to_dict("records"):
        exit_date = t[f"exit|{exit_name}"]
        open_pos = [p for p in open_pos if p[0] > t["entry_date"]]
        if any(p[1] == t["ticker"] for p in open_pos):
            continue
        available = capital - sum(p[2] for p in open_pos)
        risk_sh = t["entry"] - t["stop"]
        qty = int(risk_pct * capital / risk_sh // LOT * LOT)
        if qty == 0 and LOT * risk_sh <= max_risk_pct * capital:
            qty = LOT
        while qty > 0 and qty * t["entry"] > available:
            qty -= LOT
        if qty == 0:
            continue
        value = qty * t["entry"]
        pnl = qty * (t[f"px|{exit_name}"] - t["entry"]) - COST * value
        open_pos.append((exit_date, t["ticker"], value))
        rows.append(dict(entry_date=t["entry_date"], exit_date=exit_date, ticker=t["ticker"],
                         score=t["score"], value=value, risk=qty * risk_sh, pnl=pnl,
                         R=t[f"R|{exit_name}"]))
    return pd.DataFrame(rows)


def period(df, col, a, b):
    return df[(df[col] >= a) & (df[col] < b)]


def summary(pf: pd.DataFrame, a, b) -> dict:
    years = (b - a).days / 365.25
    if pf.empty:
        return {"R$/ano": 0.0, "pior queda": 0.0, "operações": 0, "acerto": np.nan,
                "R médio": np.nan, "anos": {}, "sem 26/10": 0.0}
    eq = pf.sort_values("exit_date")["pnl"].cumsum()
    hit = (pf["entry_date"] < SHOCK) & (pf["exit_date"] >= SHOCK)
    return {"R$/ano": pf["pnl"].sum() / years,
            "pior queda": float((eq.cummax().clip(lower=0) - eq).max()),
            "operações": len(pf), "acerto": (pf["pnl"] > 0).mean(), "R médio": pf["R"].mean(),
            "anos": pf.groupby(pf["entry_date"].dt.year)["pnl"].sum().to_dict(),
            "sem 26/10": pf.loc[~hit, "pnl"].sum() / years}


def brl(x):
    return f"R$ {x:+,.0f}".replace(",", ".")


def years_txt(d):
    return ", ".join(f"{y}: {brl(v)}" for y, v in d.items())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="dados/picking")
    ap.add_argument("--market", default="dados/bova11_d1.csv")
    ap.add_argument("--start", default="2022-06-01")
    ap.add_argument("--split", default="2025-01-01")
    ap.add_argument("--out")
    args = ap.parse_args()
    start, split = pd.Timestamp(args.start), pd.Timestamp(args.split)
    end = pd.Timestamp.today().normalize()
    mkt = pd.read_csv(args.market, parse_dates=["time"], index_col="time")

    rows, closes = [], {}
    for f in sorted(Path(args.data).glob("*_d1.csv.gz")):
        t = f.name.split("_")[0]
        d = pd.read_csv(f, parse_dates=["time"], index_col="time")
        d = d[d.index < end]
        closes[t] = d["close"]
        rows += simulate(t, d, features(d, mkt))
    sig = pd.DataFrame(rows)
    sig = sig[sig["entry_date"] >= start]
    ins = period(sig, "entry_date", start, split)
    oos = period(sig, "entry_date", split, end)
    L = [f"# Score por setups de gráfico diário (só compra)\n",
         f"Escolha: {start:%d/%m/%Y} a {split - pd.Timedelta(days=1):%d/%m/%Y}. Fora da amostra: "
         f"{split:%d/%m/%Y} a {end - pd.Timedelta(days=1):%d/%m/%Y}. {len(closes)} ações. "
         f"Sinais confirmados: {len(ins)} na escolha, {len(oos)} Fora da amostra. Resultados em "
         "R (múltiplos do risco) e em R$ por ano na carteira de R$ 10 mil com 1% de risco por "
         "operação.\n"]

    # 1. cada setup e cada saída, sinal a sinal (sem limite de capital), em R médio
    L += ["## 1. Setups sozinhos (R médio por sinal, sem limite de capital)\n",
          "| setup | sinais escolha | " + " | ".join(f"escolha {e}" for e in EXITS) + " | " +
          " | ".join(f"FA {e}" for e in EXITS) + " |",
          "|---|---|" + "---|" * (2 * len(EXITS))]
    for s in ("s_pullback", "s_consolidacao", "s_reteste"):
        a, b = ins[ins[s]], oos[oos[s]]
        L.append(f"| {s[2:]} | {len(a)} | " + " | ".join(f"{a[f'R|{e}'].mean():+.3f}" for e in EXITS)
                 + " | " + " | ".join(f"{b[f'R|{e}'].mean():+.3f}" for e in EXITS) + " |")

    # 2. escolha da saída e pesos (só escolha)
    best_exit = max(EXITS, key=lambda e: ins[f"R|{e}"].mean())
    y = ins[f"R|{best_exit}"].clip(-3, 10).to_numpy()
    # pullback é a referência (todo sinal tem ao menos um setup: evita colinearidade)
    regs = [k for k in COMPONENTS if k != "s_pullback"]
    X = ins[regs].astype(float).to_numpy()
    X1 = np.column_stack([np.ones(len(X)), X])
    coef, *_ = np.linalg.lstsq(X1, y, rcond=None)
    w = pd.Series(coef[1:], index=regs).reindex(COMPONENTS, fill_value=0.0)
    unit = w[w > 0].min() if (w > 0).any() else 1.0
    unit = max(unit, w.max() / 3)                     # até 3 pontos por componente
    points = (w / unit).round().clip(lower=0, upper=3).astype(int)
    L += [f"\n## 2. Pesos do score (regressão no período de escolha, saída: {best_exit})\n",
          "| componente | sinais com | R médio com | R médio sem | coeficiente | pontos |",
          "|---|---|---|---|---|---|"]
    for k in COMPONENTS:
        r = ins[f"R|{best_exit}"]
        L.append(f"| {k} | {ins[k].mean():.0%} | {r[ins[k]].mean():+.3f} | "
                 f"{r[~ins[k]].mean():+.3f} | {w[k]:+.3f} | **{points[k]}** |")
    for df in (sig, ins, oos):
        df["score"] = df[COMPONENTS].astype(int).to_numpy() @ points.to_numpy()

    # 3. gatilho: score mínimo escolhido pela carteira no período de escolha
    L += ["\n## 3. Gatilho (score mínimo)\n",
          "| score mínimo | escolha R$/ano | escolha operações | FA R$/ano | FA por ano | "
          "FA sem 26/10 | FA operações | FA acerto | FA R médio | FA pior queda |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    best, best_val = None, -np.inf
    for k in range(0, int(points.sum()) + 1):
        si = summary(portfolio(ins[ins["score"] >= k], best_exit), start, split)
        so = summary(portfolio(oos[oos["score"] >= k], best_exit), split, end)
        if si["operações"] < 60:
            continue
        if si["R$/ano"] > best_val and (si["R$/ano"] > 0 or best is None):
            best, best_val = k, si["R$/ano"]
        L.append(f"| {k} | {brl(si['R$/ano'])} | {si['operações']} | **{brl(so['R$/ano'])}** | "
                 f"{years_txt(so['anos'])} | {brl(so['sem 26/10'])} | {so['operações']} | "
                 f"{so['acerto']:.0%} | {so['R médio']:+.2f} | R$ {so['pior queda']:,.0f} |"
                 .replace(",", ".").replace(". 2", ", 2"))

    # 4. resultado final e comparação
    pf_i = portfolio(ins[ins["score"] >= best], best_exit)
    pf_o = portfolio(oos[oos["score"] >= best], best_exit)
    si, so = summary(pf_i, start, split), summary(pf_o, split, end)
    px = pd.DataFrame(closes)
    bh = {}
    for name, (a, b) in (("escolha", (start, split)), ("FA", (split, end))):
        p = px.loc[a:b - pd.Timedelta(days=1)]
        r = (p.iloc[-1] / p.iloc[0] - 1).mean()
        bh[name] = CAPITAL * r / ((b - a).days / 365.25)
    L += [f"\n## 4. Regra escolhida: score >= {best}, saída {best_exit}, risco 1%\n",
          "| | escolha | Fora da amostra |", "|---|---|---|",
          f"| R$ por ano | {brl(si['R$/ano'])} | **{brl(so['R$/ano'])}** |",
          f"| por ano | {years_txt(si['anos'])} | {years_txt(so['anos'])} |",
          f"| sem o choque de 26/10/2026 | — | {brl(so['sem 26/10'])} |",
          f"| operações | {si['operações']} | {so['operações']} |",
          f"| acerto | {si['acerto']:.0%} | {so['acerto']:.0%} |",
          f"| R médio por operação | {si['R médio']:+.2f} | {so['R médio']:+.2f} |",
          f"| pior queda | R$ {si['pior queda']:,.0f} | R$ {so['pior queda']:,.0f} |".replace(",", "."),
          f"| comprar e segurar as {len(closes)} ações (R$/ano) | {brl(bh['escolha'])} | "
          f"{brl(bh['FA'])} |"]
    # risco 2%
    s2 = summary(portfolio(oos[oos["score"] >= best], best_exit, risk_pct=0.02, max_risk_pct=0.02),
                 split, end)
    L.append(f"| com risco de 2% por operação (FA) | — | {brl(s2['R$/ano'])} "
             f"(pior queda R$ {s2['pior queda']:,.0f}) |".replace(",", "."))
    text = "\n".join(L) + "\n"
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n" + __doc__, encoding="utf-8")


if __name__ == "__main__":
    main()
