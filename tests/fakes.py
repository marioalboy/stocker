from __future__ import annotations

import pandas as pd

from stocker.broker import AccountInfo, Broker, BrokerError, Deal, OrderResult, Side, SymbolSpec


class FakeBroker(Broker):
    """Corretora em memória para testes: executa tudo no último preço."""

    def __init__(self, bars: dict[str, pd.DataFrame], is_demo: bool = True, equity: float = 10_000,
                 daily: dict[str, pd.DataFrame] | None = None):
        self.bars = bars
        self.daily = daily or {}  # barras D1 (dias anteriores), por ativo
        self.cursor = {s: len(df) for s, df in bars.items()}
        self.is_demo = is_demo
        self.equity = equity
        self.positions: dict[str, float] = {}
        self.orders: list[dict] = []
        self.deal_log: list[Deal] = []
        self.connected = False

    def connect(self):
        self.connected = True

    def shutdown(self):
        self.connected = False

    def account(self):
        return AccountInfo(1, "fake", self.is_demo, self.equity, self.equity)

    def symbol_spec(self, symbol):
        if symbol.startswith("WIN"):
            return SymbolSpec(symbol, 5.0, 1, 1, 100)
        return SymbolSpec(symbol, 0.01, 100, 100, 100_000)

    def closed_bars(self, symbol, timeframe, count):
        if timeframe == "D1" and symbol in self.daily:
            return self.daily[symbol].iloc[-count:]
        if symbol not in self.bars:
            raise BrokerError(f"sem barras para {symbol}")
        df = self.bars[symbol].iloc[: self.cursor[symbol]]
        return df.iloc[-count:]

    def recent_bars(self, symbol, timeframe, count):
        # não há barra em formação aqui: as mesmas de closed_bars (FakeBroker.closed_bars,
        # para que subclasses que pulam a última barra não afetem este método)
        return FakeBroker.closed_bars(self, symbol, timeframe, count)

    def last_price(self, symbol, side):
        return float(FakeBroker.closed_bars(self, symbol, "", 1)["close"].iloc[-1])

    def position(self, symbol):
        return self.positions.get(symbol, 0.0)

    def open_positions(self):
        return {s: v for s, v in self.positions.items() if v != 0}

    def market_order(self, symbol, side, volume, sl=None, tp=None, comment=""):
        sign = 1 if side is Side.BUY else -1
        before = self.positions.get(symbol, 0.0)
        self.positions[symbol] = before + sign * volume
        price = self.last_price(symbol, side)
        self.orders.append(dict(symbol=symbol, side=side, volume=volume, sl=sl, tp=tp))
        when = self.bars[symbol].index[self.cursor[symbol] - 1]
        self.deal_log.append(Deal(when, symbol, side, volume, price,
                                  is_exit=before != 0 and (before > 0) != (sign > 0)))
        return OrderResult(len(self.orders), price, volume)

    def deals(self, symbol, since):
        return [d for d in self.deal_log if d.symbol == symbol and d.time >= since]


def make_bars(closes, start="2026-11-27 10:00", freq="5min") -> pd.DataFrame:
    idx = pd.date_range(start, periods=len(closes), freq=freq)
    closes = pd.Series(closes, index=idx, dtype=float)
    return pd.DataFrame({
        "open": closes.shift(1).fillna(closes.iloc[0]),
        "high": closes + 1,
        "low": closes - 1,
        "close": closes,
        "volume": 100,
    })
