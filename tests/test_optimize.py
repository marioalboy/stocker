import math

import pandas as pd
import pytest

from stocker import optimize as opt

from fakes import make_bars


def _trades(rows):
    df = pd.DataFrame(rows, columns=opt.TRADE_COLUMNS)
    df["entry_time"] = pd.to_datetime(df["entry_time"])
    df["exit_time"] = pd.to_datetime(df["exit_time"])
    return df.astype({"pnl": float})


def test_param_grid_produto_cartesiano():
    specs = opt.param_grid("x", {"a": [1, 2], "b": ["p", "q", "r"]})
    assert len(specs) == 6
    assert specs[0] == {"name": "x", "a": 1, "b": "p"}
    assert specs[-1] == {"name": "x", "a": 2, "b": "r"}


def test_resample_m5_para_m15():
    bars = make_bars(range(100, 112), start="2026-11-27 09:00")  # 12 barras = 1 hora
    out = opt.resample_bars(bars, "M15")
    assert list(out.index.strftime("%H:%M")) == ["09:00", "09:15", "09:30", "09:45"]
    first = bars.iloc[:3]
    assert out.iloc[0]["open"] == first["open"].iloc[0]
    assert out.iloc[0]["high"] == first["high"].max()
    assert out.iloc[0]["low"] == first["low"].min()
    assert out.iloc[0]["close"] == first["close"].iloc[-1]
    assert out.iloc[0]["volume"] == first["volume"].sum()


def test_resample_nao_cria_barras_fora_do_pregao():
    a = make_bars([1, 2, 3], start="2026-11-26 17:00")
    b = make_bars([4, 5, 6], start="2026-11-27 09:00")
    out = opt.resample_bars(pd.concat([a, b]), "M15")
    assert len(out) == 2


def test_make_windows_comeca_no_primeiro_mes_completo():
    idx = pd.date_range("2023-05-02", "2024-12-15", freq="D")
    w = opt.make_windows(idx, train_months=12, test_months=3)
    assert w[0].train_start == pd.Timestamp("2023-06-01")
    assert w[0].test_start == pd.Timestamp("2024-06-01")
    assert w[0].test_end == pd.Timestamp("2024-09-01")
    assert w[1].test_start == pd.Timestamp("2024-09-01")
    # a última janela termina no fim dos dados
    assert w[-1].test_start == pd.Timestamp("2024-12-01")
    assert w[-1].test_end == pd.Timestamp("2024-12-16")


def test_metrics():
    days = pd.date_range("2026-01-05", periods=4, freq="B")
    trades = _trades([
        ("2026-01-05 10:00", "2026-01-05 11:00", 100),
        ("2026-01-06 10:00", "2026-01-06 11:00", -50),
        ("2026-01-06 12:00", "2026-01-06 13:00", -30),
        ("2026-01-07 10:00", "2026-01-07 11:00", 60),
    ])
    m = opt.metrics(trades, days)
    assert m["trades"] == 4
    assert m["pnl"] == pytest.approx(80)
    assert m["win_rate"] == pytest.approx(0.5)
    assert m["profit_factor"] == pytest.approx(160 / 80)
    assert m["max_dd"] == pytest.approx(80)
    daily = pd.Series([100, -80, 60, 0.0])  # o 4º dia, sem operação, conta como zero
    assert m["sharpe"] == pytest.approx(daily.mean() / daily.std() * math.sqrt(252))


def test_metrics_sem_operacoes():
    m = opt.metrics(_trades([]), pd.date_range("2026-01-05", periods=3, freq="B"))
    assert m == {"trades": 0, "pnl": 0.0, "win_rate": 0.0, "profit_factor": 0.0,
                 "max_dd": 0.0, "sharpe": 0.0}


def _daily_trades(pnl_by_month: dict[str, float]):
    """Uma operação por dia útil, com o resultado do mês (com ruído) em cada dia."""
    rows = []
    for month, pnl in pnl_by_month.items():
        for i, d in enumerate(pd.date_range(month, periods=20, freq="B")):
            rows.append((d + pd.Timedelta(hours=10), d + pd.Timedelta(hours=11),
                         pnl + (5 if i % 2 else -5)))
    return _trades(rows)


def test_walk_forward_escolhe_pelo_treino_e_mede_no_teste():
    days = pd.date_range("2026-01-01", "2026-04-30", freq="B")
    windows = opt.make_windows(days, train_months=2, test_months=1)
    assert [w.test_start.month for w in windows] == [3, 4]
    # A vai bem em jan/fev e mal depois; B o contrário
    a = _daily_trades({"2026-01": 10, "2026-02": 10, "2026-03": -10, "2026-04": -10})
    b = _daily_trades({"2026-01": -10, "2026-02": 1, "2026-03": 10, "2026-04": 10})
    runs = [({"name": "x", "k": "A"}, a), ({"name": "x", "k": "B"}, b)]

    wf = opt.walk_forward(runs, days, windows, min_trades=10)

    # março: treino jan+fev favorece A, que perde no teste (sem olhar o futuro)
    assert wf.choices[0].spec["k"] == "A"
    assert wf.choices[0].test["pnl"] == pytest.approx(-200)
    # abril: treino fev+mar favorece B
    assert wf.choices[1].spec["k"] == "B"
    assert wf.choices[1].test["pnl"] == pytest.approx(200)
    assert wf.oos_metrics["pnl"] == pytest.approx(0)
    assert wf.oos_metrics["trades"] == 40


def test_walk_forward_fica_de_fora_sem_combinacao_positiva():
    days = pd.date_range("2026-01-01", "2026-03-31", freq="B")
    windows = opt.make_windows(days, train_months=2, test_months=1)
    ruim = _daily_trades({"2026-01": -10, "2026-02": -10, "2026-03": 50})
    wf = opt.walk_forward([({"name": "x"}, ruim)], days, windows, min_trades=10)
    assert wf.choices[0].spec is None
    assert wf.oos_metrics["trades"] == 0


def test_walk_forward_ignora_combinacao_com_poucas_operacoes():
    days = pd.date_range("2026-01-01", "2026-03-31", freq="B")
    windows = opt.make_windows(days, train_months=2, test_months=1)
    poucas = _trades([("2026-01-05 10:00", "2026-01-05 11:00", 1000)])
    normal = _daily_trades({"2026-01": 10, "2026-02": 10, "2026-03": 10})
    runs = [({"name": "x", "k": "poucas"}, poucas), ({"name": "x", "k": "normal"}, normal)]
    wf = opt.walk_forward(runs, days, windows, min_trades=10)
    assert wf.choices[0].spec["k"] == "normal"


def test_run_grid_descarta_invalidas_e_bate_com_backtest_direto():
    from stocker.backtest import run_backtest
    from stocker.strategy import build_strategy

    bars = make_bars([100 + (i % 7) * 3 - (i % 5) * 2 for i in range(300)])
    specs = [{"name": "ma_cross", "fast": 3, "slow": 8},
             {"name": "ma_cross", "fast": 8, "slow": 3}]  # inválida
    runs = opt.run_grid(bars, specs, {"point_value": 0.2}, jobs=1)
    assert [s["fast"] for s, _ in runs] == [3]
    direto = run_backtest(bars, build_strategy(specs[0]), point_value=0.2)
    assert runs[0][1]["pnl"].sum() == pytest.approx(direto.net_pnl)
    assert len(runs[0][1]) == len(direto.trades)
