"""Conexão com o terminal MetaTrader 5 (somente Windows).

Requer o terminal MT5 da corretora instalado, logado e com "Algo Trading"
habilitado. A biblioteca `MetaTrader5` conversa com o terminal local.
"""

from __future__ import annotations

import logging
import time as time_mod

import pandas as pd

from ..config import MT5Config
from .base import (
    AccountInfo,
    Broker,
    BrokerError,
    Deal,
    LiveTradingBlocked,
    OpenPosition,
    OrderResult,
    Side,
    SymbolSpec,
)

log = logging.getLogger(__name__)


def _import_mt5():
    try:
        import MetaTrader5 as mt5  # type: ignore[import-not-found]
    except ImportError as exc:
        raise BrokerError(
            "biblioteca MetaTrader5 indisponível: rode com o Python do Windows "
            "e instale com `pip install MetaTrader5`"
        ) from exc
    return mt5


class MT5Broker(Broker):
    def __init__(self, config: MT5Config, allow_live: bool = False):
        self.config = config
        self.allow_live = allow_live
        self.mt5 = _import_mt5()
        self._connected = False

    # -- conexão --------------------------------------------------------------

    def connect(self) -> None:
        kwargs = {}
        if self.config.terminal_path:
            kwargs["path"] = self.config.terminal_path
        if self.config.login:
            kwargs["login"] = int(self.config.login)
            if self.config.password:
                kwargs["password"] = self.config.password
            if self.config.server:
                kwargs["server"] = self.config.server
        if not self.mt5.initialize(**kwargs):
            raise BrokerError(f"falha ao conectar no MT5: {self.mt5.last_error()}")
        self._connected = True

        info = self.mt5.account_info()
        if info is None:
            raise BrokerError(f"MT5 sem conta logada: {self.mt5.last_error()}")
        if info.margin_mode == self.mt5.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING:
            raise BrokerError("conta em modo hedging; o robô assume conta netting (padrão B3)")
        terminal = self.mt5.terminal_info()
        if terminal is not None and not terminal.trade_allowed:
            log.warning("'Algo Trading' está desligado no terminal: ordens serão recusadas")
        self._check_live_allowed()
        log.info("conectado: conta %s em %s (%s)", info.login, info.server,
                 "DEMO" if self._is_demo(info) else "REAL")

    def shutdown(self) -> None:
        if self._connected:
            self.mt5.shutdown()
            self._connected = False

    def _is_demo(self, info) -> bool:
        return info.trade_mode == self.mt5.ACCOUNT_TRADE_MODE_DEMO

    def _check_live_allowed(self) -> None:
        info = self.mt5.account_info()
        if info is None:
            raise BrokerError(f"MT5 sem conta logada: {self.mt5.last_error()}")
        if not self._is_demo(info) and not self.allow_live:
            raise LiveTradingBlocked(
                f"conta {info.login} NÃO é demo e operação real não foi liberada"
            )

    # -- consultas ------------------------------------------------------------

    def account(self) -> AccountInfo:
        info = self.mt5.account_info()
        if info is None:
            raise BrokerError(f"account_info falhou: {self.mt5.last_error()}")
        return AccountInfo(
            login=info.login,
            server=info.server,
            is_demo=self._is_demo(info),
            balance=info.balance,
            equity=info.equity,
            currency=info.currency,
        )

    def _symbol_info(self, symbol: str):
        if not self.mt5.symbol_select(symbol, True):
            raise BrokerError(f"símbolo {symbol} indisponível: {self.mt5.last_error()}")
        info = self.mt5.symbol_info(symbol)
        if info is None:
            raise BrokerError(f"symbol_info({symbol}) falhou: {self.mt5.last_error()}")
        return info

    def symbol_spec(self, symbol: str) -> SymbolSpec:
        info = self._symbol_info(symbol)
        return SymbolSpec(
            symbol=symbol,
            tick_size=info.trade_tick_size or info.point,
            volume_min=info.volume_min,
            volume_step=info.volume_step,
            volume_max=info.volume_max,
        )

    def closed_bars(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame:
        # posição 1 = pula a barra em formação
        return self._rates(symbol, timeframe, 1, count)

    def recent_bars(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame:
        return self._rates(symbol, timeframe, 0, count)

    def _rates(self, symbol: str, timeframe: str, start: int, count: int) -> pd.DataFrame:
        tf = getattr(self.mt5, f"TIMEFRAME_{timeframe.upper()}", None)
        if tf is None:
            raise BrokerError(f"timeframe inválido: {timeframe}")
        rates = self.mt5.copy_rates_from_pos(symbol, tf, start, count)
        if rates is None or len(rates) == 0:
            raise BrokerError(f"sem barras para {symbol}: {self.mt5.last_error()}")
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")  # horário do servidor
        df["volume"] = df["real_volume"].where(df["real_volume"] > 0, df["tick_volume"])
        return df.set_index("time")[["open", "high", "low", "close", "volume"]]

    def max_bars(self) -> int:
        """Quantas barras fechadas dá para pedir de uma vez: o terminal recusa pedidos
        que passem de "Máx. barras no gráfico" (maxbars)."""
        info = self.mt5.terminal_info()
        return max(int(getattr(info, "maxbars", 100_000)) - 2, 1000)

    def tick(self, symbol: str, wait_seconds: float = 3.0):
        """Última cotação. Logo depois de entrar no Market Watch o ativo pode ainda não
        ter recebido nenhum tick: espera um pouco antes de desistir."""
        deadline = time_mod.monotonic() + wait_seconds
        while True:
            tick = self.mt5.symbol_info_tick(symbol)
            if tick is not None and tick.time:
                return tick
            if time_mod.monotonic() >= deadline:
                raise BrokerError(f"sem cotação para {symbol}: {self.mt5.last_error()}")
            time_mod.sleep(0.2)

    def last_price(self, symbol: str, side: Side) -> float:
        self._symbol_info(symbol)  # garante o ativo no Market Watch
        tick = self.tick(symbol)
        price = tick.ask if side is Side.BUY else tick.bid
        return price or tick.last

    def position(self, symbol: str) -> float:
        positions = self.mt5.positions_get(symbol=symbol)
        if positions is None:
            raise BrokerError(f"positions_get({symbol}) falhou: {self.mt5.last_error()}")
        net = 0.0
        for p in positions:
            net += p.volume if p.type == self.mt5.POSITION_TYPE_BUY else -p.volume
        return net

    def open_positions(self) -> dict[str, float]:
        positions = self.mt5.positions_get()
        if positions is None:
            raise BrokerError(f"positions_get falhou: {self.mt5.last_error()}")
        net: dict[str, float] = {}
        for p in positions:
            sign = 1 if p.type == self.mt5.POSITION_TYPE_BUY else -1
            net[p.symbol] = net.get(p.symbol, 0.0) + sign * p.volume
        return {s: v for s, v in net.items() if abs(v) > 1e-9}

    def position_details(self) -> list[OpenPosition]:
        positions = self.mt5.positions_get()
        if positions is None:
            raise BrokerError(f"positions_get falhou: {self.mt5.last_error()}")
        return [OpenPosition(
            symbol=p.symbol,
            side=Side.BUY if p.type == self.mt5.POSITION_TYPE_BUY else Side.SELL,
            volume=p.volume, price_open=p.price_open, price_current=p.price_current,
            sl=p.sl or None, tp=p.tp or None, profit=p.profit,
            opened_at=pd.Timestamp(p.time, unit="s"), ticket=p.ticket,
        ) for p in positions]

    def deals(self, symbol: str, since: pd.Timestamp) -> list[Deal]:
        # Janela folgada (o terminal trata as datas do pedido com fuso próprio) e filtro
        # exato pelo horário do servidor de cada negócio.
        start = (since - pd.Timedelta(days=1)).to_pydatetime()
        end = (pd.Timestamp.now() + pd.Timedelta(days=2)).to_pydatetime()
        raw = self.mt5.history_deals_get(start, end, group=symbol)
        if raw is None:
            raise BrokerError(f"history_deals_get({symbol}) falhou: {self.mt5.last_error()}")
        out = []
        for d in raw:
            when = pd.Timestamp(d.time, unit="s")
            if d.symbol != symbol or when < since or d.type not in (
                    self.mt5.DEAL_TYPE_BUY, self.mt5.DEAL_TYPE_SELL):
                continue
            out.append(Deal(
                time=when, symbol=d.symbol,
                side=Side.BUY if d.type == self.mt5.DEAL_TYPE_BUY else Side.SELL,
                volume=d.volume, price=d.price,
                is_exit=d.entry in (self.mt5.DEAL_ENTRY_OUT, self.mt5.DEAL_ENTRY_INOUT,
                                    self.mt5.DEAL_ENTRY_OUT_BY),
                by_stop=d.reason == self.mt5.DEAL_REASON_SL,
            ))
        return sorted(out, key=lambda x: x.time)

    # -- ordens ---------------------------------------------------------------

    def _filling(self, info) -> int:
        if info.filling_mode & 1:  # SYMBOL_FILLING_FOK
            return self.mt5.ORDER_FILLING_FOK
        if info.filling_mode & 2:  # SYMBOL_FILLING_IOC
            return self.mt5.ORDER_FILLING_IOC
        return self.mt5.ORDER_FILLING_RETURN

    def market_order(
        self,
        symbol: str,
        side: Side,
        volume: float,
        sl: float | None = None,
        tp: float | None = None,
        comment: str = "",
    ) -> OrderResult:
        # Revalida a cada ordem: a conta logada no terminal pode ter mudado.
        self._check_live_allowed()
        info = self._symbol_info(symbol)
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(volume),
            "type": self.mt5.ORDER_TYPE_BUY if side is Side.BUY else self.mt5.ORDER_TYPE_SELL,
            "price": self.last_price(symbol, side),
            "deviation": self.config.deviation,
            "magic": self.config.magic,
            "comment": comment[:31],
            "type_time": self.mt5.ORDER_TIME_DAY,
            "type_filling": self._filling(info),
        }
        if sl:
            request["sl"] = float(sl)
        if tp:
            request["tp"] = float(tp)

        result = self.mt5.order_send(request)
        if result is None:
            raise BrokerError(f"order_send falhou: {self.mt5.last_error()}")
        if result.retcode not in (self.mt5.TRADE_RETCODE_DONE, self.mt5.TRADE_RETCODE_DONE_PARTIAL):
            raise BrokerError(f"ordem recusada ({result.retcode}): {result.comment}")
        return OrderResult(
            order_id=result.order,
            price=result.price,
            volume=result.volume,
            comment=result.comment,
        )
