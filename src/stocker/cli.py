"""Linha de comando: `stocker run`, `stocker backtest` e `stocker check`."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

from .backtest import run_backtest
from .broker import BrokerError
from .config import Config, InstrumentConfig, load_config
from .strategy import build_strategy


def _setup_logging(verbose: bool) -> None:
    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("logs/stocker.log", encoding="utf-8"),
        ],
    )


def cmd_run(args) -> int:
    from .broker.mt5 import MT5Broker
    from .engine import Engine

    config = load_config(args.config)
    broker = MT5Broker(config.mt5, allow_live=config.live_unlocked)
    Engine(config, broker).run(poll_seconds=args.poll)
    return 0


def cmd_backtest(args) -> int:
    config = load_config(args.config)
    inst = next((i for i in config.instruments if i.symbol == args.symbol), None)
    if inst is None:
        print(f"ativo {args.symbol} não está no config", file=sys.stderr)
        return 2
    bars = pd.read_csv(args.csv, parse_dates=["time"], index_col="time")
    result = run_backtest(
        bars,
        build_strategy(inst.strategy),
        volume=inst.volume,
        point_value=inst.point_value,
        stop_distance=inst.stop_distance,
        take_distance=inst.take_distance,
        cost_per_side=args.cost,
        allow_short=inst.allow_short,
        **(
            dict(
                entry_start=config.session.start,
                entry_end=config.session.stop_new_entries,
                flatten_at=config.session.flatten_at,
            )
            if inst.day_trade
            else {}
        ),
    )
    print(result.summary())
    return 0


def cmd_check(args) -> int:
    from .broker.mt5 import MT5Broker
    from .diagnostics import run_check

    if Path(args.config).exists():
        config = load_config(args.config)
    else:
        print(f"(sem {args.config}: testando só o WIN$AUTO com a configuração padrão)")
        config = Config(instruments=(InstrumentConfig("WIN$AUTO", point_value=0.20),))
    try:
        broker = MT5Broker(config.mt5, allow_live=config.live_unlocked)
    except BrokerError as exc:
        print(f"[FALHA] {exc}")
        return 1

    def confirm(question: str) -> bool:
        return args.yes or input(question).strip().lower() in ("s", "sim", "y", "yes")

    ok = run_check(config, broker, order_test=args.order_test, confirm=confirm)
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="stocker")
    parser.add_argument("-c", "--config", default="config/config.yaml")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="roda o robô conectado ao MT5")
    run.add_argument("--poll", type=float, default=5.0, help="segundos entre ciclos")
    run.set_defaults(func=cmd_run)

    bt = sub.add_parser("backtest", help="backtest a partir de um CSV de barras")
    bt.add_argument("symbol", help="símbolo como está no config (ex.: PETR4)")
    bt.add_argument("csv", help="CSV com colunas time,open,high,low,close,volume")
    bt.add_argument("--cost", type=float, default=0.0, help="custo por lado, em R$ por unidade")
    bt.set_defaults(func=cmd_backtest)

    ck = sub.add_parser("check", help="testa a conexão com o MT5 e os ativos do config")
    ck.add_argument("--order-test", metavar="SIMBOLO", nargs="?", const="WIN$AUTO",
                    help="na conta DEMO, compra o volume mínimo e zera em seguida "
                         "(padrão: WIN$AUTO)")
    ck.add_argument("--yes", action="store_true", help="não pede confirmação da ordem de teste")
    ck.set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    _setup_logging(args.verbose)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
