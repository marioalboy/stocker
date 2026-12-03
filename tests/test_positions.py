import pandas as pd
import pytest

from stocker.broker import OpenPosition, Side
from stocker.positions import change_pct, format_positions, stop_distance_pct


def _pos(symbol="PETR4", side=Side.BUY, volume=100, open_=38.50, current=39.27, sl=37.80,
         tp=None, profit=77.0, when="2026-12-03 10:42"):
    return OpenPosition(symbol=symbol, side=side, volume=volume, price_open=open_,
                        price_current=current, sl=sl, tp=tp, profit=profit,
                        opened_at=pd.Timestamp(when))


def test_variacao_e_distancia_do_stop_comprado():
    p = _pos(open_=40.0, current=42.0, sl=39.9)
    assert change_pct(p) == pytest.approx(5.0)
    assert stop_distance_pct(p) == pytest.approx(5.0)


def test_variacao_e_distancia_do_stop_vendido():
    p = _pos(side=Side.SELL, open_=100.0, current=95.0, sl=99.75)
    assert change_pct(p) == pytest.approx(5.0)
    assert stop_distance_pct(p) == pytest.approx(5.0)


def test_sem_stop_nao_tem_distancia():
    assert stop_distance_pct(_pos(sl=None)) is None


def test_tabela_com_entrada_atual_stop_e_total():
    lines = format_positions([
        _pos(),
        _pos(symbol="WINZ26", side=Side.SELL, volume=2, open_=128455.0, current=128300.0,
             sl=129055.0, profit=62.0, when="2026-12-03 09:15"),
    ])
    text = "\n".join(lines)
    assert lines[0].split()[:8] == ["ativo", "lado", "qtd", "entrada", "atual", "var", "stop",
                                    "até"]
    assert "alvo" not in lines[0]  # nenhuma posição tem alvo
    petr = next(line for line in lines if line.startswith("PETR4"))
    assert petr.split()[:8] == ["PETR4", "comprado", "100", "38,50", "39,27", "+2,00%",
                                "37,80", "-3,74%"]
    assert "+R$ 77,00" in petr and "03/12 10:42" in petr
    win = next(line for line in lines if line.startswith("WINZ26"))
    assert win.split()[:7] == ["WINZ26", "vendido", "2", "128455", "128300", "+0,12%", "129055"]
    assert "resultado aberto: +R$ 139,00" in text
    assert "[AVISO]" not in text


def test_avisa_sem_stop_e_stop_ultrapassado_e_mostra_alvo():
    lines = format_positions([
        _pos(symbol="VALE3", sl=None, tp=70.0, profit=-1234.5),
        _pos(symbol="ITUB4", current=37.70, sl=37.80, profit=-80.0),
    ])
    text = "\n".join(lines)
    assert "alvo" in lines[0]
    assert "SEM STOP" in text
    assert "[AVISO] VALE3: sem stop na corretora" in text
    assert "[AVISO] ITUB4: cotação 37,70 já passou do stop 37,80" in text
    assert "resultado aberto: -R$ 1.314,50" in text


def test_sem_posicoes():
    assert format_positions([]) == ["nenhuma posição aberta"]
