"""Diagnóstico da conexão com o MT5: `stocker check`.

Confere terminal, conta, símbolos, cotação, barras e profundidade do histórico. Com
`order_test`, envia uma ordem de compra do volume mínimo e a zera em seguida, SOMENTE
em conta demo e sem posição prévia no ativo.
"""

from __future__ import annotations

import time as time_mod
from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

import pandas as pd

from .broker import BrokerError, Side
from .broker.mt5 import MT5Broker
from .config import Config
from .contracts import resolve_symbol

OK, WARN, FAIL = "OK   ", "AVISO", "FALHA"


class Report:
    def __init__(self, out: Callable[[str], None] = print):
        self.out = out
        self.failures = 0
        self.warnings = 0

    def line(self, status: str, text: str) -> None:
        if status == FAIL:
            self.failures += 1
        elif status == WARN:
            self.warnings += 1
        self.out(f"[{status}] {text}")

    def section(self, title: str) -> None:
        self.out(f"\n== {title} ==")


def _fmt_ts(epoch: int) -> str:
    return pd.to_datetime(epoch, unit="s").strftime("%Y-%m-%d %H:%M:%S")


def run_check(
    config: Config,
    broker: MT5Broker,
    order_test: str | None = None,
    confirm: Callable[[str], bool] | None = None,
    out: Callable[[str], None] = print,
    now: datetime | None = None,
) -> bool:
    """Roda o diagnóstico; devolve True se não houve falha."""
    rep = Report(out)
    mt5 = broker.mt5
    tz = ZoneInfo(config.session.timezone)
    now = now or datetime.now(tz)

    rep.section("Biblioteca e terminal")
    rep.line(OK, f"biblioteca MetaTrader5 {getattr(mt5, '__version__', '?')}")
    try:
        broker.connect()
    except BrokerError as exc:
        rep.line(FAIL, f"conexão: {exc}")
        rep.out("\nDica: abra o terminal da Clear, faça login na conta demo e rode de novo.")
        return False

    try:
        term = mt5.terminal_info()
        rep.line(OK, f"terminal: {term.name} ({term.company}), build {term.build}")
        rep.line(OK if term.connected else FAIL,
                 "terminal conectado ao servidor" if term.connected
                 else "terminal SEM conexão com o servidor da corretora")
        rep.line(OK if term.trade_allowed else WARN,
                 "Algo Trading ligado" if term.trade_allowed
                 else "Algo Trading DESLIGADO: ligue o botão 'Algo Trading' na barra do MT5")
        if getattr(term, "tradeapi_disabled", False):
            rep.line(WARN, "negociação pela API Python desativada nas opções do terminal")

        _check_account(rep, broker)
        symbols = _check_symbols(rep, broker, config, now)
        _check_bars(rep, broker, config, symbols)
        if order_test:
            _order_test(rep, broker, resolve_symbol(order_test, now.date()), confirm)
    finally:
        broker.shutdown()

    rep.section("Resultado")
    if rep.failures:
        rep.out(f"{rep.failures} falha(s), {rep.warnings} aviso(s).")
    else:
        rep.out(f"Tudo certo ({rep.warnings} aviso(s)).")
    return rep.failures == 0


def _check_account(rep: Report, broker: MT5Broker) -> None:
    mt5 = broker.mt5
    rep.section("Conta")
    info = mt5.account_info()
    acc = broker.account()
    rep.line(OK if acc.is_demo else WARN,
             f"conta {acc.login} em {acc.server}: {'DEMO' if acc.is_demo else 'REAL'}")
    rep.line(OK, f"saldo {acc.balance:,.2f} {acc.currency}, patrimônio {acc.equity:,.2f}")
    netting = info.margin_mode == mt5.ACCOUNT_MARGIN_MODE_RETAIL_NETTING
    rep.line(OK if netting else WARN,
             "modo netting (padrão B3)" if netting else f"modo de margem {info.margin_mode}")
    if not info.trade_expert:
        rep.line(WARN, "a conta não aceita ordens de robôs (trade_expert = False)")


def _check_symbols(rep: Report, broker: MT5Broker, config: Config, now: datetime) -> list[str]:
    mt5 = broker.mt5
    rep.section("Ativos do config")
    resolved = []
    for inst in config.instruments:
        symbol = resolve_symbol(inst.symbol, now.date())
        label = symbol if symbol == inst.symbol else f"{inst.symbol} -> {symbol}"
        try:
            spec = broker.symbol_spec(symbol)
        except BrokerError as exc:
            rep.line(FAIL, f"{label}: {exc}")
            continue
        resolved.append(symbol)
        info = mt5.symbol_info(symbol)
        rep.line(OK, f"{label}: {info.description or ''} | tick {spec.tick_size:g}, "
                     f"volume mín. {spec.volume_min:g}, passo {spec.volume_step:g}")

        # valor do ponto: tick_value / tick_size deve bater com point_value do config
        if info.trade_tick_value and spec.tick_size:
            per_point = info.trade_tick_value / spec.tick_size
            match = abs(per_point - inst.point_value) < 1e-6 * max(1, per_point)
            rep.line(OK if match else WARN,
                     f"{symbol}: valor do ponto {per_point:g} R$ "
                     + ("(bate com o config)" if match
                        else f"(config diz point_value {inst.point_value:g})"))
        if info.trade_mode != mt5.SYMBOL_TRADE_MODE_FULL:
            rep.line(WARN, f"{symbol}: negociação restrita (trade_mode {info.trade_mode})")

        try:
            tick = broker.tick(symbol)
        except BrokerError:
            rep.line(WARN, f"{symbol}: sem cotação")
            continue
        tick_time = pd.to_datetime(tick.time, unit="s")
        age = (now.replace(tzinfo=None) - tick_time).total_seconds()
        quote = f"compra {tick.bid:g} / venda {tick.ask:g} / último {tick.last:g}"
        if abs(age) < 120:
            rep.line(OK, f"{symbol}: cotação ao vivo ({quote}); relógio do servidor "
                         f"{'igual ao' if abs(age) < 60 else 'perto do'} horário de Brasília")
        else:
            rep.line(OK, f"{symbol}: último negócio em {_fmt_ts(tick.time)} (horário do "
                         f"servidor; mercado provavelmente fechado) - {quote}")

    rep.section("Séries contínuas do mini índice (para backtest)")
    found = mt5.symbols_get("WIN*") or ()
    continuous = sorted(s.name for s in found if "$" in s.name)
    if continuous:
        rep.line(OK, f"disponíveis: {', '.join(continuous)}")
    else:
        rep.line(WARN, "nenhuma série contínua WIN$ encontrada; o histórico terá que "
                       "juntar os contratos vencidos")
    return resolved


def _check_bars(rep: Report, broker: MT5Broker, config: Config, symbols: list[str]) -> None:
    mt5 = broker.mt5
    rep.section("Barras e histórico")
    for inst, symbol in zip(config.instruments, symbols):
        try:
            bars = broker.closed_bars(symbol, inst.timeframe, 100)
        except BrokerError as exc:
            rep.line(FAIL, f"{symbol} {inst.timeframe}: {exc}")
            continue
        rep.line(OK, f"{symbol} {inst.timeframe}: {len(bars)} barras fechadas, a última "
                     f"às {bars.index[-1]:%Y-%m-%d %H:%M}")
        tf = getattr(mt5, f"TIMEFRAME_{inst.timeframe.upper()}")
        # o terminal recusa pedidos a partir de "Máx. barras no gráfico" (maxbars)
        limit = max(int(getattr(mt5.terminal_info(), "maxbars", 100_000)) - 1, 1000)
        depth = mt5.copy_rates_from_pos(symbol, tf, 0, limit)
        if depth is not None and len(depth):
            rep.line(OK, f"{symbol} {inst.timeframe}: histórico desde "
                         f"{_fmt_ts(int(depth['time'][0]))[:10]} ({len(depth):,} barras)")
            if len(depth) >= limit:
                rep.line(WARN, f"{symbol}: o histórico pode ir mais longe; aumente 'Máx. barras "
                               "no gráfico' em Ferramentas > Opções > Gráficos")
        else:
            rep.line(WARN, f"{symbol} {inst.timeframe}: não foi possível medir o histórico "
                           f"({mt5.last_error()})")


def _order_test(rep: Report, broker: MT5Broker, symbol: str,
                confirm: Callable[[str], bool] | None) -> None:
    rep.section(f"Ordem de teste em {symbol}")
    acc = broker.account()
    if not acc.is_demo:
        rep.line(FAIL, "ordem de teste só é permitida em conta DEMO; nada foi enviado")
        return
    if broker.position(symbol) != 0:
        rep.line(FAIL, f"já existe posição em {symbol}; nada foi enviado")
        return
    spec = broker.symbol_spec(symbol)
    volume = spec.volume_min
    if confirm and not confirm(f"Comprar {volume:g} {symbol} a mercado na DEMO e zerar "
                               "em seguida? [s/N] "):
        rep.line(WARN, "ordem de teste cancelada pelo usuário")
        return

    price = broker.last_price(symbol, Side.BUY)
    distance = 200 * spec.tick_size  # stop/alvo largos, só para testar o envio
    started = time_mod.perf_counter()
    try:
        buy = broker.market_order(
            symbol, Side.BUY, volume,
            sl=spec.round_price(price - distance), tp=spec.round_price(price + distance),
            comment="stocker check",
        )
    except BrokerError as exc:
        rep.line(FAIL, f"compra recusada: {exc}")
        return
    rep.line(OK, f"compra executada: ordem {buy.order_id}, {buy.volume:g} a {buy.price:g} "
                 f"({(time_mod.perf_counter() - started) * 1000:.0f} ms)")

    time_mod.sleep(1)
    held = broker.position(symbol)
    rep.line(OK if held == volume else WARN, f"posição registrada no terminal: {held:g}")

    try:
        sell = broker.market_order(symbol, Side.SELL, volume, comment="stocker check")
    except BrokerError as exc:
        rep.line(FAIL, f"ZERAGEM FALHOU: {exc}. Zere {symbol} manualmente no MT5!")
        return
    rep.line(OK, f"zeragem executada: ordem {sell.order_id} a {sell.price:g}")
    time_mod.sleep(1)
    left = broker.position(symbol)
    rep.line(OK if left == 0 else FAIL,
             "posição zerada" if left == 0 else f"ainda há posição {left:g}: zere no MT5!")
