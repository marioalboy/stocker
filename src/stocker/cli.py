"""Linha de comando: `stocker run`, `picking`, `noticias`, `backtest`, `optimize`, `export`,
`flatten`, `posicoes` e `check`."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from .backtest import run_backtest
from .broker import BrokerError
from .config import Config, InstrumentConfig, load_config
from .strategy import build_strategy


def ask_yes(question: str) -> bool:
    """Confirmação s/N. Sem terminal para responder, vale não. Ignora o BOM que o
    PowerShell 5.1 põe no texto enviado por pipe (ex.: "s" | stocker flatten)."""
    try:
        answer = input(question)
    except EOFError:
        return False
    return answer.lstrip("﻿").strip().lower() in ("s", "sim", "y", "yes")


def _parse_hhmm(value: str):
    from .strategy._util import parse_time

    try:
        return parse_time(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"horário inválido {value!r}; use HH:MM") from None


def _with_session_overrides(config: Config, args) -> Config:
    """Troca a janela de entradas e a zeragem do config pelas de --entry-end/--flatten-at."""
    from dataclasses import replace

    changes = {}
    if getattr(args, "entry_end", None):
        changes["stop_new_entries"] = args.entry_end
    if getattr(args, "flatten_at", None):
        changes["flatten_at"] = args.flatten_at
    if not changes:
        return config
    session = replace(config.session, **changes)
    if not session.start < session.stop_new_entries <= session.flatten_at:
        raise SystemExit(f"horários inválidos: é preciso início {session.start:%H:%M} < fim "
                         f"das entradas {session.stop_new_entries:%H:%M} <= zeragem "
                         f"{session.flatten_at:%H:%M}")
    return replace(config, session=session)


def _add_session_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--entry-end", type=_parse_hhmm, metavar="HH:MM",
                   help="não abre posição a partir deste horário (padrão: o do config)")
    p.add_argument("--flatten-at", type=_parse_hhmm, metavar="HH:MM",
                   help="zera as posições de day trade neste horário (padrão: o do config)")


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
    for noisy in ("httpx", "httpx2", "anthropic"):  # uma linha por chamada HTTP
        logging.getLogger(noisy).setLevel(logging.DEBUG if verbose else logging.WARNING)


def cmd_run(args) -> int:
    from .broker.mt5 import MT5Broker
    from .engine import Engine

    config = load_config(args.config)
    broker = MT5Broker(config.mt5, allow_live=config.live_unlocked)
    Engine(config, broker).run(poll_seconds=args.poll, exit_at_end_of_day=args.sair_no_fim)
    return 0


def cmd_backtest(args) -> int:
    config = _with_session_overrides(load_config(args.config), args)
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
    if args.start or args.end:
        result = result.between(
            pd.Timestamp(args.start) if args.start else None,
            pd.Timestamp(args.end) + pd.Timedelta(days=1) if args.end else None,
        )
    print(result.summary())
    yearly = result.by_year()
    if len(yearly) > 1:
        print("\n| ano | operações | resultado | acerto | drawdown máx. |")
        print("|---|---|---|---|---|")
        for r in yearly.itertuples():
            print(f"| {r.year} | {r.trades} | R$ {r.pnl:,.2f} | {r.win_rate:.0%} "
                  f"| R$ {r.max_dd:,.2f} |")
    return 0


def _fmt_params(spec: dict | None, keys) -> str:
    if spec is None:
        return "(fica de fora)"
    return ", ".join(f"{k}={spec[k]}" for k in keys if k in spec)


def _fmt_row(label: str, m: dict) -> str:
    pf = "∞" if m["profit_factor"] == float("inf") else f"{m['profit_factor']:.2f}"
    return (f"| {label} | {m['trades']} | R$ {m['pnl']:,.2f} | {m['win_rate']:.0%} | {pf} "
            f"| R$ {m['max_dd']:,.2f} | {m['sharpe']:.2f} |")


def cmd_optimize(args) -> int:
    from . import optimize as opt

    config = _with_session_overrides(load_config(args.config), args)
    inst = next((i for i in config.instruments if i.symbol == args.symbol), None)
    if inst is None:
        print(f"ativo {args.symbol} não está no config", file=sys.stderr)
        return 2
    if not inst.day_trade:
        print("a otimização walk-forward só vale para ativos com day_trade: true",
              file=sys.stderr)
        return 2
    if args.strategy not in opt.DEFAULT_GRIDS:
        print(f"sem grade para {args.strategy}; disponíveis: {sorted(opt.DEFAULT_GRIDS)}",
              file=sys.stderr)
        return 2

    bars = pd.read_csv(args.csv, parse_dates=["time"], index_col="time")
    if args.timeframe:
        bars = opt.resample_bars(bars, args.timeframe)
    timeframe = (args.timeframe or inst.timeframe).upper()
    bt_kwargs = dict(
        volume=inst.volume, point_value=inst.point_value, stop_distance=inst.stop_distance,
        take_distance=inst.take_distance, cost_per_side=args.cost,
        allow_short=inst.allow_short and not args.long_only, entry_start=config.session.start,
        entry_end=config.session.stop_new_entries, flatten_at=config.session.flatten_at,
    )
    grid = opt.DEFAULT_GRIDS[args.strategy]
    specs = opt.param_grid(args.strategy, grid)
    print(f"{args.strategy} em {args.symbol} {timeframe}: {len(specs)} combinações, "
          f"{len(bars):,} barras...")
    runs = opt.run_grid(bars, specs, bt_kwargs, jobs=args.jobs)

    days = bars.index.normalize().unique()
    windows = opt.make_windows(bars.index, args.train, args.test)
    if not windows:
        print("histórico curto demais para o treino pedido", file=sys.stderr)
        return 1
    wf = opt.walk_forward(runs, days, windows, min_trades=args.min_trades)

    base_spec = (dict(inst.strategy) if inst.strategy.get("name") == args.strategy
                 else {"name": args.strategy})
    (_, base_trades), = opt.run_grid(bars, [base_spec], bt_kwargs, jobs=1)
    base_oos = opt.fixed_params_oos(base_trades, days, windows)

    keys = [k for k, v in grid.items() if len(v) > 1]
    first, last = windows[0].test_start, windows[-1].test_end - pd.Timedelta(days=1)
    header = "| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |"
    sep = "|---|---|---|---|---|---|---|"
    lines = [
        f"# Otimização walk-forward: `{args.strategy}` em {args.symbol} ({timeframe})",
        "",
        f"- Dados: `{args.csv}`, {bars.index[0]:%d/%m/%Y} a {bars.index[-1]:%d/%m/%Y} "
        f"({len(bars):,} barras)",
        f"- Operações: {'comprado e vendido' if bt_kwargs['allow_short'] else 'só comprado'}",
        f"- Custo: R$ {args.cost:.2f} por contrato por lado; volume {inst.volume:g}; stop de "
        f"proteção {inst.stop_distance} pontos; sessão {config.session.start:%H:%M}–"
        f"{config.session.stop_new_entries:%H:%M}, zeragem {config.session.flatten_at:%H:%M}",
        f"- Grade: {len(runs)} combinações válidas de {len(specs)}; escolha pelo maior Sharpe "
        f"no treino de {args.train} meses (mínimo {args.min_trades} operações), testada nos "
        f"{args.test} meses seguintes",
        "",
        f"## Fora da amostra ({first:%d/%m/%Y} a {last:%d/%m/%Y})",
        "",
        header, sep,
        _fmt_row("walk-forward", wf.oos_metrics),
        _fmt_row("parâmetros fixos do config" if base_spec.get("name") == inst.strategy.get(
            "name") else "parâmetros padrão da estratégia", base_oos),
        "",
        "## Janelas",
        "",
        "| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |",
        "|---|---|---|---|---|",
    ]
    for c in wf.choices:
        end = c.window.test_end - pd.Timedelta(days=1)
        sharpe = f"{c.train['sharpe']:.2f}" if c.train else "-"
        lines.append(f"| {c.window.test_start:%m/%Y}–{end:%m/%Y} | {_fmt_params(c.spec, keys)} "
                     f"| {sharpe} | {c.test['trades']} | R$ {c.test['pnl']:,.2f} |")

    oos = wf.oos_trades
    if len(oos):
        lines += ["", "## Fora da amostra por ano", "",
                  "| ano | operações | resultado | acerto |", "|---|---|---|---|"]
        for year, g in oos.groupby(oos["entry_time"].dt.year):
            lines.append(f"| {year} | {len(g)} | R$ {g['pnl'].sum():,.2f} | "
                         f"{(g['pnl'] > 0).mean():.0%} |")

    full = [(s, opt.metrics(t, days)) for s, t in runs if len(t) >= args.min_trades]
    full.sort(key=lambda x: x[1]["sharpe"], reverse=True)
    lines += [
        "",
        f"## {args.top} melhores no histórico inteiro (dentro da amostra: otimista)",
        "",
        "| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |",
        sep,
    ]
    lines += [_fmt_row(_fmt_params(s, keys), m) for s, m in full[: args.top]]
    report = "\n".join(lines) + "\n"

    print(report)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"relatório gravado em {args.out}")
    return 0


def cmd_flatten(args) -> int:
    from .broker.mt5 import MT5Broker
    from .contracts import resolve_symbol
    from .flatten import flatten_positions, select_positions

    config = load_config(args.config) if Path(args.config).exists() else Config()
    symbols = [resolve_symbol(s, date.today()) for s in args.symbol] if args.symbol else None
    try:
        broker = MT5Broker(config.mt5, allow_live=config.live_unlocked)
        broker.connect()
    except BrokerError as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    try:
        account = broker.account()
        positions = select_positions(broker, symbols)
        if not positions:
            print("nenhuma posição aberta" + (f" em {', '.join(symbols)}" if symbols else ""))
            return 0

        kind = "DEMO" if account.is_demo else "REAL"
        print(f"conta {account.login} em {account.server} ({kind}): posições abertas")
        for symbol, net in positions.items():
            print(f"  {symbol}: {'comprado' if net > 0 else 'vendido'} {abs(net):g}")
        print("atenção: se o robô estiver rodando, pare-o antes; senão ele pode reabrir a "
              "posição na próxima barra")
        if not args.yes and not ask_yes(f"Zerar a mercado na conta {kind}? [s/N] "):
            print("cancelado: nada foi enviado")
            return 1

        ok = True
        for o in flatten_positions(broker, positions):
            if o.error:
                ok = False
                print(f"[FALHA] {o.symbol}: {o.error}. Zere manualmente no MT5!")
            elif o.after != 0:
                ok = False
                print(f"[FALHA] {o.symbol}: ordem {o.order_id} a {o.price:g}, mas ainda há "
                      f"posição {o.after:g}. Zere manualmente no MT5!")
            else:
                print(f"[OK   ] {o.symbol}: zerado (ordem {o.order_id} a {o.price:g})")
        return 0 if ok else 1
    except BrokerError as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    finally:
        broker.shutdown()


def cmd_positions(args) -> int:
    from .broker.mt5 import MT5Broker
    from .contracts import resolve_symbol
    from .positions import format_positions

    config = load_config(args.config) if Path(args.config).exists() else Config()
    symbols = {resolve_symbol(s, date.today()) for s in args.symbol} if args.symbol else None
    try:
        broker = MT5Broker(config.mt5, allow_live=config.live_unlocked)
        broker.connect()
    except BrokerError as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    try:
        account = broker.account()
        positions = broker.position_details()
        if symbols:
            positions = [p for p in positions if p.symbol in symbols]
        kind = "DEMO" if account.is_demo else "REAL"
        print(f"conta {account.login} em {account.server} ({kind}), "
              f"patrimônio R$ {account.equity:,.2f}".replace(",", "_").replace(".", ",")
              .replace("_", "."))
        for text in format_positions(positions):
            print(text)
        return 0
    except BrokerError as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    finally:
        broker.shutdown()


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
        return args.yes or ask_yes(question)

    ok = run_check(config, broker, order_test=args.order_test, confirm=confirm)
    return 0 if ok else 1


def cmd_export(args) -> int:
    from .broker.mt5 import MT5Broker
    from .contracts import resolve_symbol
    from .export import export_bars

    config = load_config(args.config) if Path(args.config).exists() else Config()
    symbol = resolve_symbol(args.symbol, date.today())
    try:
        broker = MT5Broker(config.mt5, allow_live=config.live_unlocked)
        broker.connect()
    except BrokerError as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    try:
        limit = broker.max_bars()
        count = min(args.bars, limit) if args.bars else limit
        print(f"buscando até {count:,} barras de {symbol} {args.timeframe.upper()} "
              "(na primeira vez o terminal baixa o histórico e pode levar minutos)...")
        bars = export_bars(broker, symbol, args.timeframe, args.csv, count,
                           start=args.start, end=args.end)
    except (BrokerError, ValueError) as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    finally:
        broker.shutdown()

    print(f"{len(bars):,} barras de {symbol} {args.timeframe.upper()} "
          f"({bars.index[0]:%Y-%m-%d %H:%M} a {bars.index[-1]:%Y-%m-%d %H:%M}) -> {args.csv}")
    if count == limit and not args.start and len(bars) >= limit:
        print("aviso: atingiu o limite de 'Máx. barras no gráfico' do terminal; para mais "
              "histórico, aumente em Ferramentas > Opções > Gráficos")
    return 0


def _load_picking(path: str):
    from .picking.config import load_picking, parse_picking

    return load_picking(path) if Path(path).exists() else parse_picking({})


def cmd_picking(args) -> int:
    from .broker.mt5 import MT5Broker
    from .picking.engine import PickingEngine

    config, pick = _load_picking(args.config)
    broker = MT5Broker(config.mt5, allow_live=config.live_unlocked)
    PickingEngine(config, pick, broker).run(poll_seconds=args.poll,
                                            exit_at_end_of_day=args.sair_no_fim)
    return 0


def cmd_news(args) -> int:
    """Busca e classifica as notícias agora, sem MT5 e sem ordens (teste da chave da API)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from .picking.classify import NewsClassifier
    from .picking.config import resolve_stocks
    from .picking.news import collect_news, previous_session_close

    config, pick = _load_picking(args.config)
    today = datetime.now(ZoneInfo(config.session.timezone)).date()
    universe = resolve_stocks(pick, today)
    wanted = {t.upper() for t in args.ticker}
    stocks = [s for s in universe if not wanted or s.ticker in wanted]
    if not stocks:
        print(f"nenhuma ação do universo com esses tickers; universo: "
              f"{' '.join(s.ticker for s in universe)}", file=sys.stderr)
        return 2
    since = previous_session_close(today)
    print(f"notícias desde {since:%d/%m %H:%M} de {len(stocks)} ações...")
    news, errors = collect_news(stocks, since)
    for e in errors:
        print(f"aviso: {e}")
    classifier = NewsClassifier(model=pick.model, effort=pick.effort) if not args.no_ai else None
    for stock in stocks:
        items = news[stock.ticker]
        print(f"\n== {stock.ticker} ({stock.name}): {len(items)} notícias")
        for it in items[: args.show]:
            when = f"{it.published:%d/%m}" if it.date_only else f"{it.published:%d/%m %H:%M}"
            print(f"   [{when}] {it.source}: {it.title}")
        if classifier:
            v = classifier.classify(stock, items, today)
            print(f"   -> {v.sentiment}/{v.relevance}: {v.reason}")
    return 0


def cmd_journal(args) -> int:
    from .picking.journal import Journal

    _config, pick = _load_picking(args.config)
    journal = Journal(pick.journal_dir)
    try:
        if args.action == "exportar":
            for path in journal.export_csv(args.out or Path(pick.journal_dir) / "export"):
                print(f"{path}")
        else:
            dest = args.to or pick.backup_dir
            if not dest:
                print("sem destino: use --to PASTA ou backup_dir em stock_picking no config",
                      file=sys.stderr)
                return 2
            print(f"backup: {journal.backup(dest)}")
        return 0
    except OSError as exc:
        print(f"[FALHA] {exc}", file=sys.stderr)
        return 1
    finally:
        journal.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="stocker")
    parser.add_argument("-c", "--config", default="config/config.yaml")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="roda o robô conectado ao MT5")
    run.add_argument("--poll", type=float, default=5.0, help="segundos entre ciclos")
    run.add_argument("--sair-no-fim", action="store_true",
                     help="encerra depois da zeragem com tudo zerado (ou às 18:00); "
                          "para o agendador do Windows")
    run.set_defaults(func=cmd_run)

    bt = sub.add_parser("backtest", help="backtest a partir de um CSV de barras")
    bt.add_argument("symbol", help="símbolo como está no config (ex.: PETR4)")
    bt.add_argument("csv", help="CSV com colunas time,open,high,low,close,volume")
    bt.add_argument("--cost", type=float, default=0.0, help="custo por lado, em R$ por unidade")
    bt.add_argument("--start", type=date.fromisoformat, metavar="AAAA-MM-DD",
                    help="só conta operações abertas a partir desta data (os indicadores "
                         "usam o histórico anterior)")
    bt.add_argument("--end", type=date.fromisoformat, metavar="AAAA-MM-DD",
                    help="só conta operações abertas até esta data (inclusive)")
    _add_session_args(bt)
    bt.set_defaults(func=cmd_backtest)

    op = sub.add_parser("optimize", help="otimiza parâmetros com validação walk-forward")
    op.add_argument("symbol", help="símbolo como está no config (ex.: WIN$AUTO)")
    op.add_argument("csv", help="CSV com colunas time,open,high,low,close,volume")
    op.add_argument("--strategy", required=True, help="estratégia a otimizar")
    op.add_argument("--timeframe", help="agrupa as barras do CSV (ex.: M15 a partir de M5)")
    op.add_argument("--cost", type=float, default=0.0, help="custo por lado, em R$ por unidade")
    op.add_argument("--long-only", action="store_true",
                    help="só compras, mesmo com allow_short: true no config")
    _add_session_args(op)
    op.add_argument("--train", type=int, default=12, help="meses de treino (padrão 12)")
    op.add_argument("--test", type=int, default=3, help="meses de teste (padrão 3)")
    op.add_argument("--min-trades", type=int, default=30,
                    help="operações mínimas no treino para uma combinação valer (padrão 30)")
    op.add_argument("--top", type=int, default=10, help="linhas da tabela dentro da amostra")
    op.add_argument("--jobs", type=int, help="processos em paralelo (padrão: todos os núcleos)")
    op.add_argument("--out", help="grava o relatório em Markdown neste arquivo")
    op.set_defaults(func=cmd_optimize)

    fl = sub.add_parser("flatten", help="zera a mercado as posições abertas na conta")
    fl.add_argument("--symbol", action="append", metavar="SIMBOLO",
                    help="só este ativo (pode repetir; WIN$AUTO vira o contrato vigente); "
                         "padrão: todas as posições da conta")
    fl.add_argument("--yes", action="store_true", help="não pede confirmação")
    fl.set_defaults(func=cmd_flatten)

    ps = sub.add_parser("posicoes", help="mostra as posições abertas na conta: entrada, "
                                         "cotação atual, stop e resultado (não envia ordens)")
    ps.add_argument("--symbol", action="append", metavar="SIMBOLO",
                    help="só este ativo (pode repetir; WIN$AUTO vira o contrato vigente)")
    ps.set_defaults(func=cmd_positions)

    ex = sub.add_parser("export", help="baixa barras fechadas do MT5 para um CSV de backtest")
    ex.add_argument("symbol", help="ativo no MT5 (ex.: WIN$, PETR4); WIN$AUTO vira o "
                                   "contrato vigente")
    ex.add_argument("timeframe", help="M1, M5, M15, H1, D1...")
    ex.add_argument("csv", help="arquivo de saída (ex.: dados/win_m5.csv)")
    ex.add_argument("--bars", type=int, help="quantidade máxima de barras (padrão: todas "
                                             "que o terminal fornecer)")
    ex.add_argument("--start", type=date.fromisoformat, help="data inicial, AAAA-MM-DD")
    ex.add_argument("--end", type=date.fromisoformat, help="data final (inclusive), AAAA-MM-DD")
    ex.set_defaults(func=cmd_export)

    pk = sub.add_parser("picking", help="robô de stock picking por notícias (day trade, "
                                         "só compra)")
    pk.add_argument("--poll", type=float, default=5.0, help="segundos entre ciclos")
    pk.add_argument("--sair-no-fim", action="store_true",
                    help="encerra depois da zeragem e do relatório do dia (ou às 18:00); "
                         "para o agendador do Windows")
    pk.set_defaults(func=cmd_picking)

    nw = sub.add_parser("noticias", help="busca e classifica as notícias de hoje (sem ordens)")
    nw.add_argument("ticker", nargs="*", help="só estas ações (padrão: o universo todo)")
    nw.add_argument("--no-ai", action="store_true", help="só lista as notícias, sem o Claude")
    nw.add_argument("--show", type=int, default=8, help="manchetes mostradas por ação")
    nw.set_defaults(func=cmd_news)

    dj = sub.add_parser("diario", help="diário do stock picking (SQLite): exporta CSV ou "
                                       "faz backup")
    dj.add_argument("action", choices=("exportar", "backup"))
    dj.add_argument("--out", help="pasta dos CSVs (padrão: diario/export)")
    dj.add_argument("--to", help="pasta do backup (padrão: backup_dir do config)")
    dj.set_defaults(func=cmd_journal)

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
