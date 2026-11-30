"""Baixa do MT5 as barras M5 e D1 de todas as ações do universo do stock picking
(carteira atual do Ibovespa) para dados/picking/, para o estudo do score de gráfico.

Atenção: usar a carteira ATUAL no passado tem viés de sobrevivência (as ações que
entraram no índice costumam ter subido antes). Bom para comparar regras entre si; o
resultado absoluto tende a ser otimista.
"""
import argparse
from datetime import date
from pathlib import Path

from stocker.broker.mt5 import MT5Broker
from stocker.export import export_bars
from stocker.picking.config import load_picking, resolve_stocks


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="dados/picking")
    ap.add_argument("--config", default="config/config.yaml")
    args = ap.parse_args()
    config, pick = load_picking(args.config)
    stocks = resolve_stocks(pick, date.today())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    broker = MT5Broker(config.mt5)
    broker.connect()
    try:
        limit = broker.max_bars()
        for i, s in enumerate(stocks, 1):
            for tf in ("M5", "D1"):
                path = out / f"{s.ticker}_{tf.lower()}.csv.gz"
                bars = export_bars(broker, s.ticker, tf, path, limit)
                print(f"[{i}/{len(stocks)}] {s.ticker} {tf}: {len(bars):,} barras "
                      f"({bars.index[0]:%Y-%m-%d} a {bars.index[-1]:%Y-%m-%d})", flush=True)
    finally:
        broker.shutdown()


if __name__ == "__main__":
    main()
