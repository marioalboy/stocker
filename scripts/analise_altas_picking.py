"""Análise do pregão: as maiores altas do universo do stock picking e por que o robô não
comprou nenhuma delas.

Cruza as barras M5 gravadas no diário (tabela `barras`) com as avaliações do robô
(`avaliacoes`) e as notícias classificadas (`classificacoes`). Para cada uma das maiores
altas do dia, mostra:
- variação, gap e variação até 12:00 (fim das entradas), contra o fechamento do pregão
  anterior gravado no diário (última barra M5, não o leilão de fechamento);
- os motivos de eliminação ao longo do dia, a maior pontuação, os pontos que faltaram e a
  notícia;
- se a ação ganharia o ponto de gap com o fechamento certo, e a nota que teria
  (ver docs/pendencias_2026-12-02.md, item 2).

Uso:
    python scripts/analise_altas_picking.py [--data 2026-12-02] [--top 10] [--db diario/stocker.db]
"""

from __future__ import annotations

import argparse
import sqlite3

import pandas as pd

from stocker.picking.rules import SCORE_MAX

POINTS = ("forca_relativa", "espaco", "volume", "vwap", "abertura", "gap", "maxima", "noticia")


def missing_points(desc: str | None) -> str:
    """Pontos que a avaliação não ganhou ("" se a ação foi eliminada)."""
    if not desc or "+" not in desc:
        return ""
    got = {p.split("+")[0] for p in desc.split()}
    return " ".join(p for p in POINTS if p not in got)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", help="dia (AAAA-MM-DD); padrão: o último com barras")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--db", default="diario/stocker.db")
    ap.add_argument("--min-score", type=int, default=8)
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    bars = pd.read_sql("select * from barras", con, parse_dates=["hora"])
    bars["dia"] = bars["hora"].dt.strftime("%Y-%m-%d")
    days = sorted(bars["dia"].unique())
    day = args.data or days[-1]
    if day not in days or days.index(day) == 0:
        raise SystemExit(f"{day}: sem barras do dia ou do pregão anterior no diário")
    prev_day = days[days.index(day) - 1]

    bars = bars.sort_values("hora")
    prev = bars[bars["dia"] == prev_day].groupby("ticker")["close"].last()
    today = bars[bars["dia"] == day]
    g = today.groupby("ticker")
    morning = today[today["hora"].dt.strftime("%H:%M") < "12:00"].groupby("ticker")["close"].last()
    r = pd.DataFrame({"ant": prev, "abre": g["open"].first(), "fech": g["close"].last()})
    r["var%"] = (r["fech"] / r["ant"] - 1) * 100
    r["gap%"] = (r["abre"] / r["ant"] - 1) * 100
    r["ate_12h%"] = (morning / r["ant"] - 1) * 100

    ev = pd.read_sql("select * from avaliacoes where data = ?", con, params=(day,))
    if ev.empty:
        raise SystemExit(f"{day}: sem avaliações do robô no diário")
    ev["motivo"] = ev["eliminada"].fillna("candidata")
    r["motivos"] = ev.groupby("ticker")["motivo"].agg(
        lambda s: "; ".join(f"{k} {v}x" for k, v in s.value_counts().items()))
    r["nota_max"] = ev.groupby("ticker")["pontuacao"].max()
    best = ev.sort_values(["pontuacao", "hora"], ascending=[False, True]) \
        .drop_duplicates("ticker").set_index("ticker")
    r["1a_nota_max"] = best["hora"].where(best["pontuacao"] > 0)
    r["faltou"] = best["pontos"].map(missing_points)
    news = pd.read_sql("select ticker, sentimento || '/' || relevancia as noticia "
                       "from classificacoes where data = ?", con, params=(day,))
    r["noticia"] = news.set_index("ticker")["noticia"]

    # Nota com o ponto de gap calculado contra o fechamento certo (só candidatas sem ele).
    gap_ok = r["gap%"].between(-1, 3)
    lacks_gap = r["faltou"].str.split().map(lambda p: "gap" in p if isinstance(p, list) else False)
    r["nota_gap_certo"] = r["nota_max"] + (gap_ok & lacks_gap).astype(int)

    top = r.sort_values("var%", ascending=False).head(args.top)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 70)
    print(f"Pregão {day} (anterior: {prev_day}); {(r['var%'] > 0).sum()} de {len(r)} ações "
          f"em alta; nota mínima {args.min_score} de {SCORE_MAX}\n")
    print(top.round(2).to_string())
    would = top[top["nota_gap_certo"] >= args.min_score]
    if len(would):
        print(f"\nCom o gap contra o fechamento de {prev_day}, chegariam à nota mínima: "
              + ", ".join(f"{t} ({h})" for t, h in would["1a_nota_max"].items()))


if __name__ == "__main__":
    main()
