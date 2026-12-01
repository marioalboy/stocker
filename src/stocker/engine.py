"""Laço principal: lê barras, consulta a estratégia, aplica risco e envia ordens."""

from __future__ import annotations

import logging
import time as time_mod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

import pandas as pd

from .broker import Broker, BrokerError, LiveTradingBlocked, Side, SymbolSpec
from .config import Config, InstrumentConfig
from .contracts import resolve_symbol
from .risk import RiskManager
from .strategy import Strategy, build_strategy

log = logging.getLogger(__name__)

MIN_LIVE_BARS = 500  # barras buscadas a cada ciclo, no mínimo (ver _step_slot)
HARD_STOP = datetime.strptime("18:00", "%H:%M").time()  # limite para encerrar sozinho


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


@dataclass
class _Slot:
    """Estado de um ativo em operação."""

    cfg: InstrumentConfig
    symbol: str
    strategy: Strategy
    spec: SymbolSpec
    last_bar: pd.Timestamp | None = None


@dataclass
class Engine:
    config: Config
    broker: Broker
    clock: Callable[[], datetime] | None = None
    slots: list[_Slot] = field(default_factory=list)
    _sim_positions: dict[str, float] = field(default_factory=dict)

    def __post_init__(self):
        tz = ZoneInfo(self.config.session.timezone)
        if self.clock is None:
            self.clock = lambda: datetime.now(tz)
        self.risk = RiskManager(self.config.risk, self.config.session)

    # -- preparação -------------------------------------------------------------

    def setup(self) -> None:
        self.broker.connect()
        account = self.broker.account()
        if not account.is_demo and not self.config.live_unlocked:
            self.broker.shutdown()
            raise LiveTradingBlocked(
                f"conta {account.login} é REAL; o robô está travado para conta demo"
            )
        today = self.clock().date()
        self.slots = []
        for cfg in self.config.instruments:
            symbol = resolve_symbol(cfg.symbol, today)
            self.slots.append(
                _Slot(
                    cfg=cfg,
                    symbol=symbol,
                    strategy=build_strategy(cfg.strategy),
                    spec=self.broker.symbol_spec(symbol),
                )
            )
            log.info("ativo %s (%s) com estratégia %s", symbol, cfg.timeframe, cfg.strategy)
        self.risk.start_day(today, account.equity)

    # -- posição ----------------------------------------------------------------

    def _position(self, symbol: str) -> float:
        if self.config.dry_run:
            return self._sim_positions.get(symbol, 0.0)
        return self.broker.position(symbol)

    def _move_to(self, slot: _Slot, desired: float, reason: str) -> None:
        current = self._position(slot.symbol)
        delta = desired - current
        if abs(delta) < 1e-9:
            return
        side = Side.BUY if delta > 0 else Side.SELL
        volume = slot.spec.round_volume(abs(delta))
        if volume < slot.spec.volume_min:
            log.warning("%s: volume %.2f abaixo do mínimo %.2f", slot.symbol, volume,
                        slot.spec.volume_min)
            return

        sl = tp = None
        if desired != 0:
            price = self.broker.last_price(slot.symbol, side)
            direction = _sign(desired)
            if slot.cfg.stop_distance:
                sl = slot.spec.round_price(price - direction * slot.cfg.stop_distance)
            if slot.cfg.take_distance:
                tp = slot.spec.round_price(price + direction * slot.cfg.take_distance)

        log.info("%s %s %s %.2f (posição %.2f -> %.2f) sl=%s tp=%s",
                 "[SIMULADO]" if self.config.dry_run else "[ORDEM]",
                 slot.symbol, side.value, volume, current, desired, sl, tp)
        if self.config.dry_run:
            self._sim_positions[slot.symbol] = desired
            return
        result = self.broker.market_order(slot.symbol, side, volume, sl=sl, tp=tp,
                                          comment=f"stocker {reason}")
        log.info("%s executada: ordem %s a %.2f", slot.symbol, result.order_id, result.price)

    def flatten_all(self, reason: str) -> None:
        for slot in self.slots:
            try:
                self._move_to(slot, 0.0, reason)
            except BrokerError as exc:
                log.error("%s: falha ao zerar: %s", slot.symbol, exc)

    # -- ciclo ------------------------------------------------------------------

    def step(self) -> None:
        now = self.clock()
        account = self.broker.account()
        if self.risk.day != now.date():
            self.risk.start_day(now.date(), account.equity)
        self.risk.update_equity(account.equity)

        if self.risk.halted:
            self.flatten_all("parada do dia")
            return

        flatten_time = self.risk.is_flatten_time(now)
        for slot in self.slots:
            try:
                if flatten_time and slot.cfg.day_trade:
                    self._move_to(slot, 0.0, "zeragem")
                else:
                    self._step_slot(slot, now)
            except LiveTradingBlocked:
                raise
            except BrokerError as exc:
                log.error("%s: %s", slot.symbol, exc)

    def _step_slot(self, slot: _Slot, now: datetime) -> None:
        # Indicadores com suavização de Wilder (ATR, ADX) dependem de todo o histórico
        # recebido: com poucas barras o valor ao vivo diverge do backtest. No adx_trend
        # (período 20) 123 barras erravam a posição em 2,6% dos casos; 250 já zeravam.
        bars = self.broker.closed_bars(slot.symbol, slot.cfg.timeframe,
                                       max(slot.strategy.warmup * 3, MIN_LIVE_BARS))
        last = bars.index[-1]
        if slot.last_bar is not None and last <= slot.last_bar:
            return  # nenhuma barra nova fechou
        slot.last_bar = last

        target = slot.strategy.target_position(bars)
        if target < 0 and not slot.cfg.allow_short:
            target = 0
        desired = target * slot.cfg.volume
        desired = max(-slot.cfg.max_volume, min(slot.cfg.max_volume, desired))
        current = self._position(slot.symbol)
        self._log_bar(slot, bars, target, current, desired)
        if desired == current:
            return

        opening = desired != 0 and (abs(desired) > abs(current) or _sign(desired) != _sign(current))
        if opening:
            block = self.risk.entry_block_reason(now)
            if block:
                # Sem entradas novas: só reduz ou zera o que já existe.
                if _sign(desired) != _sign(current):
                    desired = 0.0
                else:
                    log.info("%s: entrada bloqueada (%s)", slot.symbol, block)
                    return
                if desired == current:
                    log.info("%s: entrada bloqueada (%s)", slot.symbol, block)
                    return
                opening = False

        self._move_to(slot, desired, "sinal")
        if opening:
            self.risk.register_entry()

    def _log_bar(self, slot: _Slot, bars: pd.DataFrame, target: int,
                 current: float, desired: float) -> None:
        """Uma linha por barra fechada: mostra que o robô está vivo e permite conferir
        cada decisão contra o backtest."""
        try:
            values = slot.strategy.describe(bars)
        except Exception as exc:  # o log nunca pode derrubar o robô
            values = {}
            log.debug("%s: describe falhou: %s", slot.symbol, exc)
        indicators = " ".join(f"{k}={v:.1f}" for k, v in values.items())
        log.info("%s barra %s fech. %s | sinal %+d | posição %g -> %g%s",
                 slot.symbol, f"{bars.index[-1]:%Y-%m-%d %H:%M}", f"{bars['close'].iloc[-1]:g}",
                 target, current, desired, f" | {indicators}" if indicators else "")

    def day_finished(self) -> bool:
        """Passou da zeragem e todos os ativos (todos de day trade) estão zerados; ou 18:00."""
        now = self.clock()
        if now.time() >= HARD_STOP:
            return True
        if not self.risk.is_flatten_time(now) or not all(s.cfg.day_trade for s in self.slots):
            return False
        return all(abs(self._position(s.symbol)) < 1e-9 for s in self.slots)

    def run(self, poll_seconds: float = 5.0, exit_at_end_of_day: bool = False) -> None:
        self.setup()
        log.info("robô rodando (%s); %s",
                 "dry-run" if self.config.dry_run else "enviando ordens",
                 "encerra depois da zeragem do dia" if exit_at_end_of_day
                 else "Ctrl+C para parar")
        try:
            while True:
                self.step()
                if exit_at_end_of_day and self.day_finished():
                    log.info("fim do dia: posições zeradas; encerrando")
                    break
                time_mod.sleep(poll_seconds)
        except KeyboardInterrupt:
            log.info("interrompido pelo usuário; posições abertas foram mantidas")
        finally:
            self.broker.shutdown()
