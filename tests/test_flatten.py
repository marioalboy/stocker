from stocker.broker import BrokerError, OrderResult, Side
from stocker.flatten import flatten_positions, select_positions

from fakes import FakeBroker, make_bars


def _broker(positions):
    bars = make_bars([100, 101, 102])
    broker = FakeBroker({s: bars for s in ("WINZ26", "PETR4", "VALE3")})
    broker.positions = dict(positions)
    return broker


def test_zera_comprado_e_vendido_com_ordem_contraria():
    broker = _broker({"WINZ26": -2, "PETR4": 300})
    outcomes = flatten_positions(broker, select_positions(broker), settle_seconds=0)

    assert all(o.ok for o in outcomes)
    assert broker.open_positions() == {}
    sides = {o["symbol"]: (o["side"], o["volume"]) for o in broker.orders}
    assert sides == {"WINZ26": (Side.BUY, 2), "PETR4": (Side.SELL, 300)}
    assert all(o["sl"] is None and o["tp"] is None for o in broker.orders)


def test_select_ignora_zeradas_e_filtra_por_ativo():
    broker = _broker({"WINZ26": 1, "PETR4": 0, "VALE3": 100})
    assert select_positions(broker) == {"WINZ26": 1, "VALE3": 100}
    assert select_positions(broker, ["WINZ26"]) == {"WINZ26": 1}
    assert select_positions(broker, ["PETR4"]) == {}


def test_falha_em_um_ativo_nao_impede_os_outros():
    broker = _broker({"WINZ26": 1, "VALE3": 100})
    original = broker.market_order

    def market_order(symbol, side, volume, **kw):
        if symbol == "WINZ26":
            raise BrokerError("ordem recusada (10019): sem dinheiro")
        return original(symbol, side, volume, **kw)

    broker.market_order = market_order
    outcomes = {o.symbol: o for o in flatten_positions(broker, select_positions(broker),
                                                        settle_seconds=0)}
    assert not outcomes["WINZ26"].ok and "recusada" in outcomes["WINZ26"].error
    assert outcomes["VALE3"].ok
    assert broker.open_positions() == {"WINZ26": 1}


def test_execucao_parcial_aparece_como_nao_zerada():
    broker = _broker({"WINZ26": 3})

    def partial(symbol, side, volume, **kw):
        broker.positions[symbol] -= 1  # só 1 de 3 executou
        return OrderResult(7, 100.0, 1)

    broker.market_order = partial
    (o,) = flatten_positions(broker, select_positions(broker), settle_seconds=0)
    assert not o.ok and o.after == 2 and o.error is None
