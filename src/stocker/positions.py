"""Consulta das posições abertas (`stocker posicoes`): só lê, nunca envia ordem."""

from __future__ import annotations

from .broker import OpenPosition, Side


def _num(value: float) -> str:
    """Preço sem zeros sobrando: 38.5 -> 38,50; 128455.0 -> 128455."""
    if float(value).is_integer() and abs(value) >= 1000:
        return f"{value:.0f}"
    return f"{value:.2f}".replace(".", ",")


def _pct(value: float) -> str:
    return f"{value:+.2f}%".replace(".", ",")


def _money(value: float) -> str:
    text = f"{abs(value):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{'-' if value < 0 else '+'}R$ {text}"


def change_pct(p: OpenPosition) -> float:
    """Variação a favor da posição desde a entrada, em %."""
    sign = 1 if p.side is Side.BUY else -1
    return sign * (p.price_current / p.price_open - 1) * 100


def stop_distance_pct(p: OpenPosition) -> float | None:
    """Quanto o preço ainda pode andar contra a posição até o stop, em % da cotação atual.
    Negativo: a cotação já passou do stop (ordem pendente de execução ou salto)."""
    if p.sl is None:
        return None
    sign = 1 if p.side is Side.BUY else -1
    return sign * (p.price_current - p.sl) / p.price_current * 100


def format_positions(positions: list[OpenPosition]) -> list[str]:
    """Tabela das posições, total do resultado aberto e avisos (sem stop, stop ultrapassado)."""
    if not positions:
        return ["nenhuma posição aberta"]
    has_tp = any(p.tp is not None for p in positions)
    header = ["ativo", "lado", "qtd", "entrada", "atual", "var", "stop", "até stop"]
    if has_tp:
        header.append("alvo")
    header += ["resultado", "desde"]
    rows = []
    for p in sorted(positions, key=lambda x: (x.symbol, x.opened_at)):
        dist = stop_distance_pct(p)
        row = [p.symbol, "comprado" if p.side is Side.BUY else "vendido", f"{p.volume:g}",
               _num(p.price_open), _num(p.price_current), _pct(change_pct(p)),
               "SEM STOP" if p.sl is None else _num(p.sl),
               "-" if dist is None else _pct(-dist)]
        if has_tp:
            row.append("-" if p.tp is None else _num(p.tp))
        row += [_money(p.profit), f"{p.opened_at:%d/%m %H:%M}"]
        rows.append(row)

    widths = [max(len(r[i]) for r in [header, *rows]) for i in range(len(header))]
    left = {0, 1, len(header) - 1}  # texto à esquerda, números à direita

    def line(cells):
        return "  ".join(c.ljust(w) if i in left else c.rjust(w)
                         for i, (c, w) in enumerate(zip(cells, widths))).rstrip()

    out = [line(header), line(["-" * w for w in widths])]
    out += [line(r) for r in rows]
    out.append(f"resultado aberto: {_money(sum(p.profit for p in positions))}")
    for p in positions:
        dist = stop_distance_pct(p)
        if dist is None:
            out.append(f"[AVISO] {p.symbol}: sem stop na corretora")
        elif dist <= 0:
            out.append(f"[AVISO] {p.symbol}: cotação {_num(p.price_current)} já passou do "
                       f"stop {_num(p.sl)}")
    return out
