"""Resolução do contrato vigente do mini-índice (WIN) na B3.

O WIN vence nos meses pares, na quarta-feira mais próxima do dia 15.
Feriados que empurram o vencimento não são tratados aqui: confira o calendário
da B3 nas semanas de vencimento.
"""

from __future__ import annotations

from datetime import date, timedelta

MONTH_CODES = {
    1: "F", 2: "G", 3: "H", 4: "J", 5: "K", 6: "M",
    7: "N", 8: "Q", 9: "U", 10: "V", 11: "X", 12: "Z",
}
AUTO_SUFFIX = "$AUTO"


def win_expiration(year: int, month: int) -> date:
    """Quarta-feira mais próxima do dia 15 do mês."""
    fifteenth = date(year, month, 15)
    delta = 2 - fifteenth.weekday()  # 2 = quarta
    if delta > 3:
        delta -= 7
    elif delta < -3:
        delta += 7
    return fifteenth + timedelta(days=delta)


def current_win_contract(today: date, roll_days: int = 2) -> str:
    """Contrato WIN a operar em `today`.

    Troca para o próximo vencimento `roll_days` dias corridos antes do
    vencimento, quando a liquidez já migrou.
    """
    year, month = today.year, today.month
    for _ in range(4):
        if month % 2 == 1:
            month += 1
        if month > 12:
            year, month = year + 1, month - 12
        if today < win_expiration(year, month) - timedelta(days=roll_days):
            return f"WIN{MONTH_CODES[month]}{year % 100:02d}"
        month += 1
    raise AssertionError("não deveria chegar aqui")


def resolve_symbol(symbol: str, today: date) -> str:
    """Troca 'WIN$AUTO' pelo contrato vigente; outros símbolos passam direto."""
    if symbol.upper() == "WIN" + AUTO_SUFFIX:
        return current_win_contract(today)
    return symbol
