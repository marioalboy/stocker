from datetime import date

from stocker.contracts import current_win_contract, resolve_symbol, win_expiration


def test_expiration_is_wednesday_closest_to_15th():
    assert win_expiration(2026, 12) == date(2026, 12, 16)  # dia 15 é terça
    assert win_expiration(2027, 2) == date(2027, 2, 17)    # dia 15 é segunda
    for year in (2026, 2027, 2028):
        for month in (2, 4, 6, 8, 10, 12):
            exp = win_expiration(year, month)
            assert exp.weekday() == 2
            assert abs((exp - date(year, month, 15)).days) <= 3


def test_current_contract_and_rollover():
    assert current_win_contract(date(2026, 11, 28)) == "WINZ26"
    assert current_win_contract(date(2026, 12, 13)) == "WINZ26"
    assert current_win_contract(date(2026, 12, 14)) == "WING27"  # 2 dias antes do vencimento
    assert current_win_contract(date(2027, 1, 5)) == "WING27"
    assert current_win_contract(date(2026, 3, 1)) == "WINJ26"


def test_resolve_symbol():
    assert resolve_symbol("WIN$AUTO", date(2026, 11, 28)) == "WINZ26"
    assert resolve_symbol("PETR4", date(2026, 11, 28)) == "PETR4"
