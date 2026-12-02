import base64
import io
import json
import sqlite3
import zipfile
from datetime import date, datetime, time, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from stocker.config import Config
from stocker.picking.classify import NO_NEWS, UNKNOWN, NewsClassifier, Verdict, build_prompt
from stocker.picking.config import FALLBACK_STOCKS, PickingConfig, parse_picking, resolve_stocks
from stocker.picking.engine import PickingEngine
from stocker.picking.journal import Journal
from stocker.picking.news import (NewsItem, Stock, google_news_url, parse_cvm_ipe,
                                  parse_google_rss, previous_session_close)
from stocker.picking.rules import (DailyContext, OpeningRange, cap_by_risk, daily_context,
                                   evaluate, lot_quantity, opening_range, position_size,
                                   simulate_trade)
from stocker.picking.universe import ibovespa_stocks, parse_portfolio

from fakes import FakeBroker

TZ = ZoneInfo("America/Sao_Paulo")
DAY = date(2026, 12, 1)  # terça


# -- notícias -----------------------------------------------------------------------

RSS = b"""<?xml version="1.0" encoding="UTF-8"?><rss><channel>
<item><title>Petrobras (PETR4) anuncia recompra - Money Times</title>
<link>https://x/1</link><pubDate>Tue, 01 Dec 2026 11:30:00 GMT</pubDate>
<source url="https://moneytimes.com.br">Money Times</source></item>
<item><title>Noticia velha - InfoMoney</title><link>https://x/2</link>
<pubDate>Fri, 27 Nov 2026 12:00:00 GMT</pubDate><source url="https://i">InfoMoney</source></item>
</channel></rss>"""


def test_parse_google_rss_filters_old_and_strips_source():
    since = previous_session_close(DAY)  # 30/11 17:00
    items = parse_google_rss(RSS, "PETR4", since)
    assert len(items) == 1
    assert items[0].title == "Petrobras (PETR4) anuncia recompra"
    assert items[0].source == "Money Times"
    assert items[0].published == datetime(2026, 12, 1, 8, 30, tzinfo=TZ)


def test_previous_session_close_skips_weekend():
    assert previous_session_close(date(2026, 11, 30)) == datetime(2026, 11, 27, 17, 0, tzinfo=TZ)


def _ipe_zip(rows):
    header = ("CNPJ_Companhia;Nome_Companhia;Codigo_CVM;Data_Referencia;Categoria;Tipo;Especie;"
              "Assunto;Data_Entrega;Tipo_Apresentacao;Protocolo_Entrega;Versao;Link_Download\r\n")
    body = "".join(
        f"x;{n};{code};{d};{cat};;;{subj};{d};AP;p;1;https://rad/{code}\r\n"
        for n, code, cat, subj, d in rows)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("ipe_cia_aberta_2026.csv", (header + body).encode("latin-1"))
    return buf.getvalue()


def test_parse_cvm_ipe_keeps_recent_material_facts_of_the_universe():
    data = _ipe_zip([
        ("PETRÓLEO", 9512, "Fato Relevante", "Aquisição de ativos", "2026-11-30"),
        ("PETRÓLEO", 9512, "Assembleia", "AGE", "2026-11-30"),
        ("PETRÓLEO", 9512, "Fato Relevante", "Antigo", "2026-11-20"),
        ("OUTRA", 1, "Fato Relevante", "Não é do universo", "2026-11-30"),
    ])
    items = parse_cvm_ipe(data, [Stock("PETR4", "Petrobras", 9512)], date(2026, 11, 30))
    assert [i.title for i in items] == ["Fato Relevante: Aquisição de ativos"]
    assert items[0].date_only and items[0].source == "CVM"


# -- classificação ------------------------------------------------------------------

class FakeClient:
    def __init__(self, text=None, stop_reason="end_turn"):
        self.calls = []
        self.text, self.stop_reason = text, stop_reason
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        content = [SimpleNamespace(type="text", text=self.text)] if self.text else []
        return SimpleNamespace(stop_reason=self.stop_reason, content=content)


STOCK = Stock("PETR4", "Petrobras", 9512)
ITEM = NewsItem("PETR4", "Money Times", "Petrobras anuncia recompra",
                datetime(2026, 12, 1, 8, 30, tzinfo=TZ))


def test_classifier_parses_structured_answer():
    client = FakeClient(json.dumps({"sentimento": "positiva", "relevancia": "alta",
                                    "motivo": "Recompra relevante."}))
    v = NewsClassifier(client=client).classify(STOCK, [ITEM], DAY)
    assert v == Verdict("positiva", "alta", "Recompra relevante.")
    kw = client.calls[0]
    assert kw["model"] == "claude-opus-5-5"
    assert kw["output_config"]["format"]["type"] == "json_schema"
    assert "Petrobras anuncia recompra" in kw["messages"][0]["content"]


def test_classifier_without_news_does_not_call_api():
    client = FakeClient("{}")
    assert NewsClassifier(client=client).classify(STOCK, [], DAY) == NO_NEWS
    assert client.calls == []


@pytest.mark.parametrize("client", [FakeClient(None, stop_reason="refusal"),
                                    FakeClient("não é json"),
                                    FakeClient(json.dumps({"sentimento": "ótima",
                                                           "relevancia": "alta", "motivo": ""}))])
def test_classifier_bad_answers_become_unknown(client):
    assert NewsClassifier(client=client).classify(STOCK, [ITEM], DAY).sentiment == UNKNOWN


def test_prompt_marks_cvm_items_by_delivery_date():
    cvm = NewsItem("PETR4", "CVM", "Fato Relevante: X", datetime(2026, 11, 30, tzinfo=TZ),
                   date_only=True)
    prompt = build_prompt(STOCK, [cvm], DAY)
    assert "entregue à CVM em segunda 30/11" in prompt
    assert "Pregão anterior: segunda 30/11, fechamento às 17:00" in prompt
    # segunda-feira: o pregão anterior é a sexta
    assert "Pregão anterior: sexta 27/11" in build_prompt(STOCK, [cvm], date(2026, 11, 30))


# -- regras -------------------------------------------------------------------------

def _bars(day, closes, start="10:00", prev=None):
    """Barras M5 com abertura = fechamento anterior e sombras de 0,05."""
    idx = pd.date_range(f"{day} {start}", periods=len(closes), freq="5min")
    c = pd.Series(closes, index=idx, dtype=float)
    o = c.shift(1).fillna(prev if prev is not None else c.iloc[0])
    return pd.DataFrame({"open": o, "high": pd.concat([o, c], axis=1).max(axis=1) + 0.05,
                         "low": pd.concat([o, c], axis=1).min(axis=1) - 0.05,
                         "close": c, "volume": 1000.0})


def test_opening_range_waits_for_last_bar_of_range():
    bars = _bars(DAY, [20.0, 20.1, 20.0, 20.4])
    assert opening_range(bars.iloc[:2], time(10), 15) is None
    orr = opening_range(bars, time(10), 15)
    assert (orr.high, orr.low) == (pytest.approx(20.15), pytest.approx(19.95))
    assert orr.end == pd.Timestamp(f"{DAY} 10:15")


def _daily(last_close=20.0, first_close=14.0, n=130, end=None):
    """Barras D1 dos pregões anteriores a DAY, indo de `first_close` a `last_close`."""
    idx = pd.bdate_range(end=end or (DAY - timedelta(days=1)), periods=n)
    c = pd.Series([first_close + (last_close - first_close) * i / (n - 1) for i in range(n)],
                  index=idx)
    return pd.DataFrame({"open": c, "high": c + 0.1, "low": c - 0.1, "close": c,
                         "volume": 1e6})


CTX = DailyContext(prev_close=20.0, ma50=18.0, ma50_before=17.5, ret60=0.10,
                   resistance=20.1, or_volume_median=2500.0)


def test_daily_context_from_history():
    m5 = pd.concat([_bars(DAY - timedelta(days=d), [20.0] * 6) for d in range(1, 8)])
    ctx = daily_context(_daily(), m5, DAY, time(10), 15)
    assert ctx.prev_close == pytest.approx(20.0) and ctx.ma50 < 20.0
    assert ctx.ma50 > ctx.ma50_before and ctx.ret60 > 0
    assert ctx.resistance == pytest.approx(20.1)
    assert ctx.or_volume_median == pytest.approx(3000.0)  # 3 barras de 1.000 na faixa
    # um dia atípico (bloco, leilão) não muda o volume típico: mediana, não média
    m5.loc[m5.index.normalize() == pd.Timestamp(DAY - timedelta(days=2)), "volume"] = 1e6
    assert daily_context(_daily(), m5, DAY, time(10), 15).or_volume_median ==         pytest.approx(3000.0)
    assert daily_context(_daily(n=40), m5, DAY, time(10), 15) is None  # pouco histórico


def test_evaluate_scores_and_blocks():
    bars = _bars(DAY, [20.0, 20.1, 20.0, 20.3, 20.4], prev=20.0)
    orr = opening_range(bars, time(10), 15)
    ev = evaluate(bars, orr, CTX, market_ret60=0.02, sentiment="positiva", relevance="alta")
    assert ev.block is None and ev.stop == pytest.approx(19.95)
    assert ev.points == {"forca_relativa": 3, "espaco": 1, "volume": 0, "vwap": 1,
                         "abertura": 1, "gap": 1, "maxima": 1, "noticia": 2}
    assert ev.score == 10 and ev.rs_margin == pytest.approx(0.08)
    # sem notícia e mais fraca que o mercado
    ev = evaluate(bars, orr, CTX, market_ret60=0.20, sentiment="neutra", relevance="alta")
    assert ev.score == 5 and ev.points["forca_relativa"] == 0
    # eliminações
    assert evaluate(bars, orr, CTX, 0.02, "negativa", "alta").block == "notícia negativa"
    down = DailyContext(20.0, 21.0, 21.5, -0.1, 25.0, None)
    assert evaluate(bars, orr, down, 0.02, "positiva", "alta").block.startswith("fora da tend")
    inside = _bars(DAY, [20.0, 20.1, 20.0, 20.1], prev=20.0)
    assert evaluate(inside, opening_range(inside, time(10), 15), CTX, 0.02, "positiva",
                    "alta").block == "na faixa de abertura ou abaixo"
    assert evaluate(bars, orr, None, 0.02, "positiva", "alta").block == "sem histórico diário"


def test_lot_quantity_and_risk_cap():
    assert lot_quantity(16.9, 5000, 100) == 200
    assert lot_quantity(42.1, 5000, 100) == 100
    assert lot_quantity(57.0, 5000, 100) == 0
    assert cap_by_risk(300, 20.0, 19.0, 100, 200) == 200  # R$ 1 de risco por ação
    assert cap_by_risk(100, 20.0, 17.0, 100, 200) == 0


def test_simulate_trade_stop_with_gap_fills_at_open():
    bars = _bars(DAY, [20.0, 20.1, 20.0, 20.4, 20.5, 19.0])
    entry, ex = simulate_trade(bars, pd.Timestamp(f"{DAY} 10:15"), stop=19.95,
                               flatten_at=time(16, 30))
    assert entry == pytest.approx(20.4)  # abertura da barra seguinte ao sinal
    assert ex.reason == "stop" and ex.price == pytest.approx(19.95)


def test_simulate_trade_flattens():
    closes = [20.0] * 3 + [20.4 + 0.01 * i for i in range(80)]  # até 16:55
    bars = _bars(DAY, closes)
    entry, ex = simulate_trade(bars, pd.Timestamp(f"{DAY} 10:15"), 19.95, time(16, 30))
    assert ex.reason == "zeragem" and ex.time == pd.Timestamp(f"{DAY} 16:30")


def test_position_size_lots_expensive_stock_and_total_limit():
    assert position_size(20.4, 100, 5000, 10000) == 200
    assert position_size(20.4, 100, 5000, 3000) == 100  # o que sobra do total
    assert position_size(20.4, 100, 5000, 1840) == 0  # nem um lote cabe no que sobra
    assert position_size(57.0, 100, 5000, 10000) == 100  # lote > R$ 5 mil: 1 lote
    assert position_size(57.0, 100, 5000, 5000) == 0  # ... só se couber no total
    assert position_size(120.0, 100, 5000, 10000) == 0


def test_config_defaults_and_overrides():
    base, pick = parse_picking({"dry_run": False, "stock_picking": {
        "entry_end": "11:30", "stocks": [{"ticker": "ABEV3", "name": "Ambev", "cvm_code": 23264}]}})
    assert not base.dry_run
    assert pick.entry_end == time(11, 30) and pick.max_total == 10000
    assert [s.ticker for s in pick.stocks] == ["ABEV3"]
    assert parse_picking({})[1].stocks is None  # padrão: carteira do Ibovespa
    with pytest.raises(ValueError):
        PickingConfig(entry_end=time(9, 30))
    with pytest.raises(ValueError):
        PickingConfig(budget_per_position=6000, max_total=5000)
    with pytest.raises(ValueError):
        PickingConfig(decision_time=time(10, 10))  # antes do fim da faixa
    assert parse_picking({"stock_picking": {"decision_time": "10:45", "min_score": 9}})[1] \
        .decision_time == time(10, 45)


# -- universo (Ibovespa) ------------------------------------------------------------

PORTFOLIO = json.dumps({"results": [
    {"cod": "PETR3", "asset": "PETROBRAS", "part": "3,100"},
    {"cod": "PETR4", "asset": "PETROBRAS", "part": "7,900"},
    {"cod": "VALE3", "asset": "VALE", "part": "10,500"},
    {"cod": "XPTO3", "asset": "NOVA EMPRESA", "part": "0,200"},
]}).encode()


def _fake_b3(calls):
    def fetch(url):
        calls.append(url)
        if "GetPortfolioDay" in url:
            return PORTFOLIO
        issuer = json.loads(base64.b64decode(url.rsplit("/", 1)[1]))["company"]
        return json.dumps({"results": [
            {"issuingCompany": "OUTRA", "codeCVM": "1"},
            {"issuingCompany": issuer, "codeCVM": {"PETR": "9512", "VALE": "4170"}.get(issuer, "99")},
        ]}).encode()
    return fetch


def test_parse_portfolio_keeps_one_class_per_company():
    assert parse_portfolio(PORTFOLIO) == [("VALE3", "VALE", 10.5), ("PETR4", "PETROBRAS", 7.9),
                                          ("XPTO3", "NOVA EMPRESA", 0.2)]


def test_ibovespa_stocks_with_names_cvm_codes_and_cache(tmp_path):
    calls = []
    stocks = ibovespa_stocks(DAY, tmp_path, fetch=_fake_b3(calls))
    assert [(s.ticker, s.cvm_code, s.ticker_only) for s in stocks] == [
        ("VALE3", 4170, True), ("PETR4", 9512, False), ("XPTO3", 99, True)]
    assert stocks[1].name == "Petrobras" and stocks[2].name == "Nova Empresa"
    n = len(calls)
    assert ibovespa_stocks(DAY, tmp_path, fetch=_fake_b3(calls)) == stocks  # cache do dia
    assert len(calls) == n

    def offline(url):
        raise OSError("sem rede")
    # outro dia, B3 fora do ar: usa a última carteira salva
    assert ibovespa_stocks(DAY + timedelta(days=1), tmp_path, fetch=offline) == stocks
    assert "%22VALE3%22" in google_news_url(stocks[0]) and "Vale" not in google_news_url(stocks[0])


def test_resolve_stocks_falls_back_to_reserve_list(tmp_path):
    def offline(url):
        raise OSError("sem rede")
    pick = PickingConfig(journal_dir=str(tmp_path))
    assert resolve_stocks(pick, DAY, fetch=offline) == list(FALLBACK_STOCKS)


# -- robô ---------------------------------------------------------------------------

def _stock_day(breakout_at: int, prev_close=20.0, scale=1.0):
    """Faixa 20,0-20,1; rompe (20,4) na barra `breakout_at` (3 = 10:15) e sobe 0,01 por barra
    (preços multiplicados por `scale`)."""
    prev = _bars(DAY - timedelta(days=1), [prev_close * scale] * 4, start="16:40")
    closes = [20.0, 20.1, 20.0] + [20.05] * (breakout_at - 3)
    closes += [20.4 + 0.01 * i for i in range(84 - len(closes))]
    return pd.concat([prev, _bars(DAY, [c * scale for c in closes], prev=prev_close * scale)])


class FakeClassifier:
    def __init__(self, verdicts):
        self.verdicts = verdicts

    def classify(self, stock, items, today):
        return self.verdicts[stock.ticker]


def _engine(tmp_path, broker, verdicts, dry_run=False, **pick_kw):
    """Sem barras D1 informadas: cada ação em alta até o fechamento de ontem (mais forte
    que o BOVA11, que fica parado)."""
    for t, df in broker.bars.items():
        last = float(df["close"].iloc[0])  # fechamento do pregão anterior
        broker.daily.setdefault(t, _daily(last, 0.7 * last))
    broker.daily.setdefault("BOVA11", _daily(100.0, 100.0))
    stocks = tuple(Stock(t, t) for t in broker.bars)
    pick = PickingConfig(journal_dir=str(tmp_path), **pick_kw)
    clock = {"now": datetime(2026, 12, 1, 9, 0, tzinfo=TZ)}
    eng = PickingEngine(Config(dry_run=dry_run), pick, broker,
                        classifier=FakeClassifier(verdicts),
                        news_fetcher=lambda stocks, since: ({s.ticker: [] for s in stocks}, []),
                        clock=lambda: clock["now"], universe=lambda day: list(stocks))
    return eng, clock


def _run_until(eng, broker, clock, until: time, step=timedelta(minutes=5)):
    while clock["now"].time() < until:
        naive = clock["now"].replace(tzinfo=None)
        for s, df in broker.bars.items():  # barras fechadas até agora
            broker.cursor[s] = int((df.index + timedelta(minutes=5) <= naive).sum())
        eng.step()
        clock["now"] += step


POS = Verdict("positiva", "alta", "boa notícia")
NEU = Verdict("neutra", "baixa", "sem notícias")


def test_full_day_ranks_by_score_up_to_total_limit(tmp_path):
    broker = FakeBroker({"AAAA3": _stock_day(4), "BBBB3": _stock_day(3), "CCCC3": _stock_day(5),
                         "DDDD3": _stock_day(6), "EEEE3": _stock_day(7), "FFFF3": _stock_day(3),
                         "GGGG3": _stock_day(3)},
                        daily={"FFFF3": _daily(20.0, 26.0)})  # F em queda nos dias anteriores
    eng, clock = _engine(tmp_path, broker, {"AAAA3": POS, "BBBB3": NEU, "CCCC3": POS,
                                            "DDDD3": POS, "EEEE3": POS, "FFFF3": POS,
                                            "GGGG3": Verdict("negativa", "alta", "ruim")})
    eng.setup()
    clock["now"] = clock["now"].replace(minute=0, second=10)
    _run_until(eng, broker, clock, time(16, 40))

    # 10:30: A e C (pontuação 10) passam na frente de B (8, sem notícia), que rompeu antes;
    # 200 cada (~R$ 4.080); para B, D e E sobram ~R$ 1.840 e 1 lote custa ~R$ 2.040
    buys = [(o["symbol"], o["volume"]) for o in broker.orders if o["side"].value == "buy"]
    assert buys == [("AAAA3", 200), ("CCCC3", 200)]
    assert broker.orders[0]["sl"] == pytest.approx(19.95)
    assert all(v == 0 for v in broker.positions.values())

    sig = Journal(tmp_path).table("sinais").set_index("ticker")
    assert sig["acao"].to_dict() == {"AAAA3": "compra", "CCCC3": "compra", "BBBB3": "registro",
                                     "DDDD3": "registro", "EEEE3": "registro"}
    assert sig.loc["AAAA3", "motivo"].startswith("pontuação 10/11 (forca_relativa+3")
    assert sig.loc["BBBB3", "motivo"].startswith("pontuação 8/11")
    assert "sem capital" in sig.loc["DDDD3", "motivo"]
    assert sig.loc["DDDD3", "qtd"] == 200  # quantidade de referência para a simulação

    ev = Journal(tmp_path).table("avaliacoes")
    first = ev[ev["hora"] == "10:25"].set_index("ticker")
    assert first.loc["FFFF3", "eliminada"] == "fora da tendência (MM50)"
    assert first.loc["GGGG3", "eliminada"] == "notícia negativa"
    assert first.loc["DDDD3", "eliminada"] == "na faixa de abertura ou abaixo"
    assert first.loc["AAAA3", "pontuacao"] == 10

    res = Journal(tmp_path).table("resultados").set_index("ticker")
    assert len(res) == 5
    assert res.loc["AAAA3", "resultado_real"] > 0
    assert res.loc["BBBB3", "motivo_saida_sim"] == "zeragem"
    assert pd.isna(res.loc["BBBB3", "resultado_real"])  # só registrado
    cls = Journal(tmp_path).table("classificacoes")
    assert set(cls["ticker"]) == {"AAAA3", "BBBB3", "CCCC3", "DDDD3", "EEEE3", "FFFF3", "GGGG3"}
    bars = Journal(tmp_path).table("barras")
    assert set(bars["ticker"]) == set(cls["ticker"]) and len(bars) > 5 * 60


class SkipLastBroker(FakeBroker):
    """Como o MT5: `closed_bars` sempre pula a barra mais recente (supondo que esteja em
    formação), mesmo quando ela já fechou; `recent_bars` traz todas."""

    def closed_bars(self, symbol, timeframe, count):
        return super().closed_bars(symbol, timeframe, count + 1).iloc[:-1]


def test_context_before_the_open_uses_yesterdays_close(tmp_path):
    """Às 09:02 ainda não há barra D1 de hoje: a última barra é a de ontem, já fechada, e o
    contexto não pode pulá-la (pendências de 02/12, item 2)."""
    def with_yesterday(d1, close):
        row = pd.DataFrame({"open": close, "high": close + 0.1, "low": close - 0.1,
                            "close": close, "volume": 1e6},
                           index=[pd.Timestamp(DAY - timedelta(days=1))])
        return pd.concat([d1, row])

    # ações em alta até sexta (20,0) e queda de 2% na segunda, véspera de DAY (19,6)
    broker = SkipLastBroker({"AAAA3": _stock_day(4, prev_close=19.6)}, daily={
        "AAAA3": with_yesterday(_daily(20.0, 14.0, end=DAY - timedelta(days=2)), 19.6),
        "BOVA11": with_yesterday(_daily(100.0, 100.0, end=DAY - timedelta(days=2)), 102.0)})
    eng, _ = _engine(tmp_path, broker, {"AAAA3": NEU})
    eng.setup()
    eng._load_universe(DAY)
    eng._load_context(DAY)
    ctx = eng.contexts["AAAA3"]
    assert ctx.prev_close == pytest.approx(19.6)
    assert eng.market_ret60 == pytest.approx(0.02)
    # abre 0,3% abaixo de ontem: ganha o ponto de gap (com o fechamento de sexta, -2,3%, não)
    bars = _bars(DAY, [19.6, 19.7, 19.6, 19.9, 20.0], prev=19.55)
    ev = evaluate(bars, opening_range(bars, time(10), 15), ctx, eng.market_ret60, "neutra",
                  "baixa")
    assert ev.points["gap"] == 1


def test_day_finished_only_after_flatten_and_report(tmp_path):
    broker = FakeBroker({"AAAA3": _stock_day(4)})
    eng, clock = _engine(tmp_path, broker, {"AAAA3": POS})
    eng.setup()
    clock["now"] = clock["now"].replace(minute=0, second=10)
    _run_until(eng, broker, clock, time(16, 0))
    assert not eng.day_finished()
    _run_until(eng, broker, clock, time(16, 40))
    assert eng.day_finished()
    clock["now"] = clock["now"] + timedelta(days=1)  # outro dia: ainda não começou
    assert not eng.day_finished()


def test_expensive_stock_buys_one_lot_when_it_fits(tmp_path):
    broker = FakeBroker({"VVVV3": _stock_day(4, scale=2.85)})  # ~R$ 58: 1 lote > R$ 5 mil
    eng, clock = _engine(tmp_path, broker, {"VVVV3": POS})
    eng.setup()
    _run_until(eng, broker, clock, time(10, 40))
    assert [(o["symbol"], o["volume"]) for o in broker.orders] == [("VVVV3", 100)]


def test_capital_is_freed_after_stop(tmp_path):
    a = _stock_day(4)
    a.loc[a.index >= pd.Timestamp(f"{DAY} 10:30"), ["open", "high", "low", "close"]] = 19.0
    broker = FakeBroker({"AAAA3": a, "CCCC3": _stock_day(5), "DDDD3": _stock_day(8)})
    eng, clock = _engine(tmp_path, broker, {"AAAA3": POS, "CCCC3": POS, "DDDD3": POS},
                         dry_run=True)
    eng.setup()
    _run_until(eng, broker, clock, time(11, 0))
    sig = Journal(tmp_path).table("sinais").set_index("ticker")
    assert sig["acao"].to_dict() == {"AAAA3": "compra", "CCCC3": "compra", "DDDD3": "compra"}


def test_restart_mid_day_does_not_repeat_signals(tmp_path):
    broker = FakeBroker({"AAAA3": _stock_day(4)})
    eng, clock = _engine(tmp_path, broker, {"AAAA3": POS})
    eng.setup()
    _run_until(eng, broker, clock, time(10, 40))
    assert len(broker.orders) == 1

    eng2, clock2 = _engine(tmp_path, broker, {"AAAA3": POS})
    eng2.setup()
    clock2["now"] = clock["now"]
    _run_until(eng2, broker, clock2, time(16, 40))
    assert [o["side"].value for o in broker.orders] == ["buy", "sell"]  # zerou, não recomprou


def test_dry_run_sends_no_orders_and_detects_stop(tmp_path):
    df = _stock_day(4)
    df.loc[df.index > pd.Timestamp(f"{DAY} 11:00"), ["open", "high", "low", "close"]] = 19.0
    broker = FakeBroker({"AAAA3": df})
    eng, clock = _engine(tmp_path, broker, {"AAAA3": POS}, dry_run=True)
    eng.setup()
    _run_until(eng, broker, clock, time(16, 40))
    assert broker.orders == []
    assert "AAAA3" in eng.closed
    res = Journal(tmp_path).table("resultados")
    assert res.loc[0, "motivo_saida_sim"] == "stop"
    assert res.loc[0, "resultado_sim"] < 0


def test_unknown_news_is_not_cached(tmp_path):
    broker = FakeBroker({"AAAA3": _stock_day(4)})
    eng, clock = _engine(tmp_path, broker, {"AAAA3": Verdict(UNKNOWN, "baixa", "erro")})
    eng.setup()
    _run_until(eng, broker, clock, time(10, 0))
    assert Journal(tmp_path).load_verdicts(DAY) is None
    assert broker.orders == []
    # mas fica registrada para análise
    assert Journal(tmp_path).table("classificacoes")["sentimento"].tolist() == [UNKNOWN]


# -- diário (SQLite) ----------------------------------------------------------------

def test_journal_keeps_each_news_item_and_the_claude_call(tmp_path):
    client = FakeClient(json.dumps({"sentimento": "positiva", "relevancia": "alta",
                                    "motivo": "Recompra."}))
    client_create = client._create

    def with_usage(**kw):
        r = client_create(**kw)
        r.usage = SimpleNamespace(input_tokens=900, output_tokens=120)
        return r
    client.beta.messages.create = with_usage
    v = NewsClassifier(client=client).classify(STOCK, [ITEM], DAY)
    assert (v.input_tokens, v.output_tokens) == (900, 120) and "PETR4" in v.prompt

    j = Journal(tmp_path)
    j.save_news(DAY, "PETR4", [ITEM], v, "claude-opus-5-5", "low")
    j.save_news(DAY, "PETR4", [ITEM], v, "claude-opus-5-5", "low")  # nova tentativa: substitui
    news = j.table("noticias")
    assert news[["ticker", "fonte", "titulo", "link"]].values.tolist() == [
        ["PETR4", "Money Times", "Petrobras anuncia recompra", ""]]
    cls = j.table("classificacoes").iloc[0]
    assert (cls["sentimento"], cls["effort"], cls["tokens_entrada"]) == ("positiva", "low", 900)
    assert json.loads(cls["resposta"])["motivo"] == "Recompra."
    assert j.load_verdicts(DAY) == {"PETR4": {"sentiment": "positiva", "relevance": "alta",
                                              "reason": "Recompra."}}


def test_journal_export_and_backup(tmp_path):
    j = Journal(tmp_path / "diario")
    j.signal(dict(id="20261201-01", data=DAY.isoformat(), hora="10:20", ticker="PETR4",
                  acao="compra", preco_entrada=42.15, qtd=100, stop=41.8))
    paths = j.export_csv(tmp_path / "export")
    sig = pd.read_csv(tmp_path / "export" / "sinais.csv", sep=";", decimal=",",
                      encoding="utf-8-sig")
    assert sig.loc[0, "preco_entrada"] == 42.15 and len(paths) == 7

    target = j.backup(tmp_path / "drive")
    with sqlite3.connect(target) as db:
        assert db.execute("SELECT ticker, qtd FROM sinais").fetchall() == [("PETR4", 100)]


def test_after_entry_end_only_observes(tmp_path):
    # AAAA3 rompe às 12:30 (barra 30): depois de entry_end, registra sem ordem
    broker = FakeBroker({"AAAA3": _stock_day(30), "BBBB3": _stock_day(4)})
    eng, clock = _engine(tmp_path, broker, {"AAAA3": POS, "BBBB3": POS})
    eng.setup()
    _run_until(eng, broker, clock, time(16, 40))
    assert [(o["symbol"], o["side"].value) for o in broker.orders] == [
        ("BBBB3", "buy"), ("BBBB3", "sell")]
    sig = Journal(tmp_path).table("sinais").set_index("ticker")
    assert sig["acao"].to_dict() == {"BBBB3": "compra", "AAAA3": "observacao"}
    assert sig.loc["AAAA3", "hora"] == "12:30"
    assert "sem ordem" in sig.loc["AAAA3", "motivo"]
    res = Journal(tmp_path).table("resultados").set_index("ticker")
    assert res.loc["AAAA3", "resultado_sim"] > 0
    assert pd.isna(res.loc["AAAA3", "resultado_real"])


def test_observation_can_be_turned_off(tmp_path):
    broker = FakeBroker({"AAAA3": _stock_day(30)})
    eng, clock = _engine(tmp_path, broker, {"AAAA3": POS}, observe_until=None)
    eng.setup()
    _run_until(eng, broker, clock, time(16, 40))
    assert broker.orders == []
    assert Journal(tmp_path).table("sinais").empty
