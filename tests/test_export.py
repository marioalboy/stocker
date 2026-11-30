from datetime import date

import pandas as pd
import pytest

from stocker.backtest import run_backtest
from stocker.broker import BrokerError
from stocker.export import export_bars
from stocker.strategy import build_strategy

from fakes import FakeBroker, make_bars


def _broker():
    # 3 dias de barras de 1h: 25/11 a 27/11, 24 barras por dia
    bars = make_bars(range(100, 172), start="2026-11-25 00:00", freq="1h")
    return FakeBroker({"WIN$": bars}), bars


def test_export_grava_csv_que_o_backtest_le(tmp_path):
    broker, bars = _broker()
    path = tmp_path / "sub" / "win.csv"  # cria a pasta que falta
    out = export_bars(broker, "WIN$", "H1", path, count=1000)

    assert len(out) == len(bars)
    assert path.read_text().splitlines()[0] == "time,open,high,low,close,volume"
    lido = pd.read_csv(path, parse_dates=["time"], index_col="time")
    pd.testing.assert_frame_equal(lido, bars, check_dtype=False, check_freq=False,
                                  check_names=False)
    # o CSV exportado roda no backtest sem conversão
    run_backtest(lido, build_strategy({"name": "ma_cross", "fast": 3, "slow": 8}),
                 volume=1, point_value=0.2)


def test_export_respeita_count(tmp_path):
    broker, bars = _broker()
    out = export_bars(broker, "WIN$", "H1", tmp_path / "x.csv", count=10)
    assert list(out.index) == list(bars.index[-10:])


def test_export_filtra_periodo_com_fim_inclusivo(tmp_path):
    broker, _ = _broker()
    out = export_bars(broker, "WIN$", "H1", tmp_path / "x.csv", count=1000,
                      start=date(2026, 11, 26), end=date(2026, 11, 26))
    assert len(out) == 24
    assert out.index[0] == pd.Timestamp("2026-11-26 00:00")
    assert out.index[-1] == pd.Timestamp("2026-11-26 23:00")


def test_export_periodo_vazio_falha_sem_gravar(tmp_path):
    broker, _ = _broker()
    path = tmp_path / "x.csv"
    with pytest.raises(BrokerError):
        export_bars(broker, "WIN$", "H1", path, count=1000, start=date(2027, 1, 1))
    assert not path.exists()


def test_export_recusa_inicio_depois_do_fim(tmp_path):
    broker, _ = _broker()
    with pytest.raises(ValueError):
        export_bars(broker, "WIN$", "H1", tmp_path / "x.csv", count=1000,
                    start=date(2026, 11, 27), end=date(2026, 11, 25))
