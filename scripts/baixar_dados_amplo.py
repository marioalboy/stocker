"""Baixa do MT5 as barras D1 de TODAS as ações e units da B3 (sem FIIs, ETFs e BDRs) para
dados/acoes_d1/, para montar o universo do Ibovespa de cada época (sem viés de
sobrevivência das ações que saíram do índice e seguem listadas).

Ações que deixaram de existir (incorporadas, fechadas) não estão no MT5: viés residual.
"""
import argparse
import re
from pathlib import Path

import MetaTrader5 as mt5
import pandas as pd

STOCK = re.compile(r"[A-Z][A-Z0-9]{3}(3|4|5|6|11)")   # B3SA3 tem dígito no emissor


def is_stock(name: str, description: str) -> bool:
    """Ações (final 3-6) e units (final 11 com "UNT" na descrição). O MT5 da Clear não
    informa o ISIN; FIIs e ETFs têm final 11 e descrição terminando em "CI"."""
    if not STOCK.fullmatch(name):
        return False
    return not name.endswith("11") or "UNT" in (description or "").upper()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="dados/acoes_d1")
    ap.add_argument("--reuse", action="store_true", help="não baixa de novo o que já existe")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not mt5.initialize():
        raise SystemExit(f"MT5: {mt5.last_error()}")
    try:
        syms = [s for s in mt5.symbols_get()
                if s.path.startswith("BOVESPA\\A VISTA") and is_stock(s.name, s.description)]
        wanted = {f"{s.name}.csv.gz" for s in syms}
        for f in out.glob("*.csv.gz"):                 # remove fundos de execuções antigas
            if f.name not in wanted:
                f.unlink()
        meta = []
        for i, s in enumerate(syms, 1):
            path = out / f"{s.name}.csv.gz"
            if args.reuse and path.exists():
                d = pd.read_csv(path, parse_dates=["time"], index_col="time")
            else:
                mt5.symbol_select(s.name, True)
                r = mt5.copy_rates_from_pos(s.name, mt5.TIMEFRAME_D1, 1, 2000)
                if r is None or len(r) < 60:
                    continue
                d = pd.DataFrame(r)
                d["time"] = pd.to_datetime(d["time"], unit="s")
                d = d.set_index("time")[["open", "high", "low", "close", "real_volume"]] \
                    .rename(columns={"real_volume": "volume"})
                d.to_csv(path)
            meta.append(dict(ticker=s.name, isin=s.isin, descricao=s.description,
                             barras=len(d), inicio=d.index[0].date(), fim=d.index[-1].date()))
            if i % 100 == 0:
                print(f"{i}/{len(syms)}", flush=True)
        pd.DataFrame(meta).to_csv(out / "_simbolos.csv", index=False)
        print(f"{len(meta)} ações com histórico gravadas em {out}")
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
