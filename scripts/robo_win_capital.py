"""Robô do WIN (config atual) com um capital, num período: por ano, antes e depois do IR de
day trade (20% sobre o lucro do mês, prejuízo compensado nos meses seguintes), com e sem
o CDI rendendo sobre a garantia. Backtest (parâmetros fixos) e fora da amostra."""
import argparse

import pandas as pd

from stocker import optimize as opt
from stocker.backtest import run_backtest
from stocker.config import load_config
from stocker.strategy import build_strategy



def ir_by_year(trades: pd.DataFrame) -> pd.DataFrame:
    monthly = trades.groupby(trades["exit_time"].dt.to_period("M"))["pnl"].sum()
    loss, rows = 0.0, []
    for month, pnl in monthly.items():
        base = pnl - loss
        tax = 0.2 * base if base > 0 else 0.0
        loss = 0.0 if base > 0 else -base
        rows.append((month.year, pnl, tax))
    df = pd.DataFrame(rows, columns=["year", "pnl", "tax"])
    return df.groupby("year")[["pnl", "tax"]].sum()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv", help="barras M5 do WIN (stocker export)")
    ap.add_argument("cdi", help="CDI diário (scripts/baixar_dados_swing.py)")
    ap.add_argument("--start", default="2024-01-01")
    ap.add_argument("--end", default=None, help="exclusivo; padrão: fim dos dados")
    ap.add_argument("--capital", type=float, default=10_000)
    args = ap.parse_args()
    config = load_config("config/config.yaml")
    inst = next(i for i in config.instruments if i.symbol == "WIN$AUTO")
    s = config.session
    bars = pd.read_csv(args.csv, parse_dates=["time"], index_col="time")
    cdi = pd.read_csv(args.cdi, parse_dates=["time"], index_col="time")["cdi"]
    CAP, START = args.capital, pd.Timestamp(args.start)
    END = pd.Timestamp(args.end) if args.end else bars.index[-1].normalize() + pd.Timedelta(days=1)
    kw = dict(volume=inst.volume, point_value=inst.point_value, stop_distance=inst.stop_distance,
              take_distance=inst.take_distance, cost_per_side=1.5, allow_short=inst.allow_short,
              entry_start=s.start, entry_end=s.stop_new_entries, flatten_at=s.flatten_at)

    res = run_backtest(bars, build_strategy(inst.strategy), **kw)
    fixed = pd.DataFrame([(t.entry_time, t.exit_time, t.pnl) for t in res.trades],
                         columns=opt.TRADE_COLUMNS)
    runs = opt.run_grid(bars, opt.param_grid("adx_trend", opt.DEFAULT_GRIDS["adx_trend"]), kw)
    days = bars.index.normalize().unique()
    wf = opt.walk_forward(runs, days, opt.make_windows(bars.index, 12, 3))

    cdi_year = (1 + cdi[(cdi.index >= START) & (cdi.index < END)]).groupby(
        lambda d: d.year).prod() - 1
    for name, trades in (("backtest, parâmetros do config", fixed),
                         ("fora da amostra (a partir de 06/2024)", wf.oos_trades)):
        t = trades[(trades["entry_time"] >= START) & (trades["entry_time"] < END)]
        yr = ir_by_year(t)
        print(f"\n## {name}\n")
        print(f"| ano | robô bruto | IR 20% | robô líquido | CDI sobre R$ {CAP:,.0f} | robô líquido + CDI |")
        print("|---|---|---|---|---|---|")
        level = CAP
        tot = dict(pnl=0.0, tax=0.0, cdi=0.0)
        for y in sorted(set(yr.index) | set(cdi_year.index)):
            pnl = yr["pnl"].get(y, 0.0)
            tax = yr["tax"].get(y, 0.0)
            c = level * cdi_year.get(y, 0.0)
            # IR do CDI (Tesouro Selic): 15% a 22,5% conforme o prazo; aqui 17,5% médio
            c_net = c * (1 - 0.175)
            level += pnl - tax + c_net
            tot["pnl"] += pnl; tot["tax"] += tax; tot["cdi"] += c_net
            print(f"| {y} | R$ {pnl:+,.0f} | R$ {-tax:,.0f} | R$ {pnl - tax:+,.0f} | "
                  f"R$ {c_net:+,.0f} | R$ {pnl - tax + c_net:+,.0f} |")
        years = (END - START).days / 365.25
        print(f"| **total** | R$ {tot['pnl']:+,.0f} | R$ {-tot['tax']:,.0f} | "
              f"R$ {tot['pnl'] - tot['tax']:+,.0f} | R$ {tot['cdi']:+,.0f} | "
              f"**R$ {level - CAP:+,.0f}** (R$ {CAP:,.0f} → R$ {level:,.0f}) |")
        print(f"| **por ano** | R$ {tot['pnl'] / years:+,.0f} | | R$ {(tot['pnl'] - tot['tax']) / years:+,.0f} "
              f"| R$ {tot['cdi'] / years:+,.0f} | R$ {(level - CAP) / years:+,.0f} |")
        eq = t["pnl"].cumsum()
        print(f"\npior queda do robô (bruto): R$ {(eq.cummax().clip(lower=0) - eq).max():,.0f}")


if __name__ == "__main__":
    main()
