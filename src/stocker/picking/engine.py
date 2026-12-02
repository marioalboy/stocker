"""Robô de stock picking (day trade, só compra) para a conta demo. Regras em rules.py."""

from __future__ import annotations

import logging
import time as time_mod
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta
from typing import Callable
from zoneinfo import ZoneInfo

import pandas as pd

from ..broker import Broker, BrokerError, LiveTradingBlocked, Side, SymbolSpec
from ..config import Config
from .classify import UNKNOWN, NewsClassifier, Verdict
from .config import PickingConfig, resolve_stocks
from .journal import Journal
from .news import Stock, collect_news, previous_session_close
from .rules import (SCORE_MAX, DailyContext, Evaluation, cap_by_risk, daily_context, evaluate,
                    opening_range, position_size, simulate_trade)

log = logging.getLogger(__name__)

HARD_STOP = datetime.strptime("18:00", "%H:%M").time()  # limite para encerrar sozinho

BARS = 200  # o dia de hoje (~85 barras M5) e o fim do pregão anterior
DAILY_BARS = 130   # MM50 de 10 pregões antes, retorno de 60 e resistência de 120 pregões
HISTORY_M5 = 2500  # ~25 pregões de M5: volume típico da faixa de abertura


class PickingEngine:
    def __init__(self, config: Config, pick: PickingConfig, broker: Broker,
                 classifier: NewsClassifier | None = None,
                 news_fetcher: Callable = collect_news,
                 clock: Callable[[], datetime] | None = None,
                 journal: Journal | None = None,
                 universe: Callable[[date], list[Stock]] | None = None):
        self.config = config
        self.pick = pick
        self.broker = broker
        self.classifier = classifier
        self.news_fetcher = news_fetcher
        self.universe = universe or (lambda day: resolve_stocks(pick, day))
        self._scan_bucket: pd.Timestamp | None = None
        tz = ZoneInfo(config.session.timezone)
        self.clock = clock or (lambda: datetime.now(tz))
        self.journal = journal or Journal(pick.journal_dir)
        self.stocks: list[Stock] = []
        self.specs: dict[str, SymbolSpec] = {}
        self.day: date | None = None
        self.range_end = (datetime.combine(date.min, pick.open_time)
                          + timedelta(minutes=pick.range_minutes)).time()

    @property
    def dry_run(self) -> bool:
        return self.config.dry_run

    # -- preparação -------------------------------------------------------------------

    def setup(self) -> None:
        self.broker.connect()
        account = self.broker.account()
        if not account.is_demo and not self.config.live_unlocked:
            self.broker.shutdown()
            raise LiveTradingBlocked(
                f"conta {account.login} é REAL; o robô está travado para conta demo")

    def _load_universe(self, day: date) -> None:
        self.stocks, self.specs = [], {}
        for stock in self.universe(day):
            try:
                self.specs[stock.ticker] = self.broker.symbol_spec(stock.ticker)
                self.stocks.append(stock)
            except BrokerError as exc:
                log.warning("%s fora do universo (não está no MT5): %s", stock.ticker, exc)
        log.info("universo de %s: %d ações: %s", day, len(self.stocks),
                 " ".join(s.ticker for s in self.stocks))
        self.journal.save_universe(day, self.stocks)

    def _load_context(self, day: date) -> None:
        """Médias, força relativa, resistência e volume usual da abertura de cada ação.

        Roda antes do pregão: usa `recent_bars` (com a última barra) e descarta as de hoje pela
        data. Com `closed_bars`, a barra D1 de ontem, já fechada, seria pulada."""
        self.contexts: dict[str, DailyContext | None] = {}
        self.market_ret60: float | None = None
        try:
            self.broker.symbol_spec(self.pick.market_symbol)  # põe no Market Watch
            m = self.broker.recent_bars(self.pick.market_symbol, "D1", DAILY_BARS)
            m = m[m.index.normalize() < pd.Timestamp(day)]
            self.market_ret60 = float(m["close"].iloc[-1] / m["close"].iloc[-61] - 1)
        except (BrokerError, IndexError) as exc:
            log.warning("sem força relativa hoje (%s indisponível: %s)",
                        self.pick.market_symbol, exc)
        for stock in self.stocks:
            try:
                d1 = self.broker.recent_bars(stock.ticker, "D1", DAILY_BARS)
                m5 = self.broker.recent_bars(stock.ticker, self.pick.timeframe, HISTORY_M5)
                self.contexts[stock.ticker] = daily_context(
                    d1, m5, day, self.pick.open_time, self.pick.range_minutes)
            except BrokerError as exc:
                log.warning("%s: sem histórico diário: %s", stock.ticker, exc)
                self.contexts[stock.ticker] = None
        ok = sum(c is not None for c in self.contexts.values())
        trend = sum(c is not None and c.prev_close > c.ma50 > c.ma50_before
                    for c in self.contexts.values())
        log.info("contexto diário: %d de %d ações com histórico, %d em tendência de alta; "
                 "%s 60 pregões: %s", ok, len(self.stocks), trend, self.pick.market_symbol,
                 "?" if self.market_ret60 is None else f"{self.market_ret60:+.1%}")

    def _new_day(self, day: date) -> None:
        self.day = day
        self._load_universe(day)
        self._load_context(day)
        self.verdicts: dict[str, Verdict] = {}
        self.news_done = False
        self.signaled: dict[str, str] = {}  # ticker -> id do sinal registrado hoje
        self.bought: dict[str, dict] = {}
        self.closed: set[str] = set()
        self.last_bar: dict[str, pd.Timestamp] = {}
        self.flattened = False
        self.reported = self.journal.results_done(day)
        self.halted: str | None = None
        self.start_equity = self.broker.account().equity
        self.seq = 0
        for row in self.journal.signals_of(day):  # robô reiniciado no meio do dia
            self.signaled[row["ticker"]] = row["id"]
            self.seq = max(self.seq, int(row["id"].split("-")[1]))
            if row["acao"] == "compra":
                self.bought[row["ticker"]] = row
        log.info("dia %s: patrimônio inicial %.2f%s", day, self.start_equity,
                 f", {len(self.signaled)} sinais já registrados" if self.signaled else "")

    # -- ciclo ------------------------------------------------------------------------

    def step(self) -> None:
        now = self.clock()
        if self.day != now.date():
            self._new_day(now.date())
        if now.weekday() >= 5:
            return
        t = now.time()
        if not self.news_done and self.pick.news_time <= t < self.pick.entry_end:
            self._load_news()
        if t >= self.pick.flatten_at:
            if not self.flattened:
                self._flatten("zeragem")
                self.flattened = True
            if not self.reported:
                self._report()
                self.reported = True
            return
        if t < self.pick.decision_time:
            return
        self._check_loss()
        # Varre as ações no primeiro minuto de cada barra de 5 minutos (tempo para a barra
        # anterior chegar do servidor); no resto do minuto não há barra nova.
        bucket = pd.Timestamp(now.replace(tzinfo=None)).floor("5min")
        if bucket == self._scan_bucket and now.replace(tzinfo=None) - bucket > timedelta(minutes=1):
            return
        self._scan_bucket = bucket
        self._scan()

    def day_finished(self) -> bool:
        """Zeragem e relatório do dia feitos (ou passou do horário limite de 18:00)."""
        now = self.clock()
        if self.day != now.date():
            return False
        return (self.flattened and self.reported) or now.time() >= HARD_STOP

    def run(self, poll_seconds: float = 5.0, exit_at_end_of_day: bool = False) -> None:
        self.setup()
        log.info("stock picking rodando (%s); %s",
                 "dry-run" if self.dry_run else "enviando ordens",
                 "encerra depois do relatório do dia" if exit_at_end_of_day
                 else "Ctrl+C para parar")
        try:
            while True:
                try:
                    self.step()
                except LiveTradingBlocked:
                    raise
                except BrokerError as exc:
                    log.error("%s", exc)
                if exit_at_end_of_day and self.day_finished():
                    log.info("fim do dia: encerrando")
                    break
                time_mod.sleep(poll_seconds)
        except KeyboardInterrupt:
            log.info("interrompido pelo usuário; posições abertas foram mantidas "
                     "(zere com `stocker flatten` se precisar)")
        finally:
            self.broker.shutdown()

    # -- notícias ---------------------------------------------------------------------

    def _load_news(self) -> None:
        self.news_done = True
        cached = self.journal.load_verdicts(self.day)
        if cached:
            self.verdicts = {k: Verdict.from_dict(v) for k, v in cached.items()}
            log.info("notícias de hoje já classificadas (cache): %s", self._news_summary())
            return
        since = previous_session_close(self.day)
        log.info("buscando notícias desde %s e classificando com %s...",
                 f"{since:%d/%m %H:%M}", self.pick.model)
        news, _errors = self.news_fetcher(self.stocks, since)
        try:
            classifier = self.classifier or NewsClassifier(model=self.pick.model,
                                                           effort=self.pick.effort)
        except Exception as exc:  # sem credencial da API, por exemplo
            log.error("classificador indisponível: %s", exc)
            classifier = None

        def classify(stock: Stock) -> Verdict:
            if classifier is None:
                return Verdict(UNKNOWN, "baixa", "classificador indisponível")
            return classifier.classify(stock, news[stock.ticker], self.day)

        with ThreadPoolExecutor(max_workers=8) as pool:
            verdicts = dict(zip((s.ticker for s in self.stocks), pool.map(classify, self.stocks)))
        self.verdicts = verdicts
        for stock in self.stocks:
            self.journal.save_news(self.day, stock.ticker, news[stock.ticker],
                                   verdicts[stock.ticker], self.pick.model, self.pick.effort)
        tokens = sum((v.input_tokens or 0) + (v.output_tokens or 0) for v in verdicts.values())
        log.info("%d chamadas ao Claude, %d tokens", sum(v.prompt is not None
                                                         for v in verdicts.values()), tokens)
        if any(v.sentiment == UNKNOWN for v in verdicts.values()):
            log.warning("houve classificações indefinidas (tabela classificacoes); "
                        "reiniciar o robô tenta de novo")
        log.info("notícias: %s", self._news_summary())

    def _news_summary(self) -> str:
        parts = [f"{t} {v.sentiment}/{v.relevance}" for t, v in self.verdicts.items()
                 if v.sentiment != "neutra" or v.relevance != "baixa"]
        return ", ".join(parts) or "nenhuma notícia relevante"

    # -- risco e posições -------------------------------------------------------------

    def _exposure(self) -> float:
        """Valor das posições abertas, pelo preço de entrada."""
        return sum(r["qtd"] * r["preco_entrada"]
                   for t, r in self.bought.items() if t not in self.closed)

    def _check_loss(self) -> None:
        if self.halted or self.dry_run:
            return
        loss = self.start_equity - self.broker.account().equity
        if loss >= self.pick.max_daily_loss:
            self.halted = f"perda no dia de R$ {loss:.2f} (limite R$ {self.pick.max_daily_loss:.2f})"
            log.warning("parada do dia: %s; zerando", self.halted)
            self._flatten("parada do dia")

    def _refresh_position(self, ticker: str, today: pd.DataFrame) -> None:
        """Marca como encerrada a compra que saiu no stop."""
        if ticker not in self.bought or ticker in self.closed:
            return
        row = self.bought[ticker]
        if self.dry_run:
            signal_bar = pd.Timestamp(f"{row['data']} {row['hora']}")
            after = today[today.index > signal_bar]
            if not after.empty and after["low"].min() <= row["stop"]:
                self.closed.add(ticker)
                log.info("[SIMULADO] %s saiu no stop %s", ticker, row["stop"])
        elif self.broker.position(ticker) <= 0:
            self.closed.add(ticker)
            log.info("%s: posição encerrada (stop)", ticker)

    def _flatten(self, reason: str) -> None:
        for ticker in list(self.bought):
            if ticker in self.closed:
                continue
            try:
                if not self.dry_run:
                    qty = self.broker.position(ticker)
                    if qty > 0:
                        res = self.broker.market_order(ticker, Side.SELL, qty,
                                                       comment=f"stocker {reason}")
                        log.info("[ORDEM] %s venda %g a %.2f (%s)", ticker, qty, res.price, reason)
                else:
                    log.info("[SIMULADO] %s zerado (%s)", ticker, reason)
                self.closed.add(ticker)
            except BrokerError as exc:
                log.error("%s: falha ao zerar: %s. Zere manualmente!", ticker, exc)

    # -- sinais -----------------------------------------------------------------------

    def _today(self, ticker: str) -> tuple[pd.DataFrame, float | None]:
        bars = self.broker.closed_bars(ticker, self.pick.timeframe, BARS)
        day = pd.Timestamp(self.day)
        days = bars.index.normalize()
        before = bars[days < day]
        return bars[days == day], (float(before["close"].iloc[-1]) if len(before) else None)

    def _scan(self) -> None:
        """Avalia todas as ações na última barra fechada e compra as melhores (ranking)."""
        candidates, evaluations = [], []
        for stock in self.stocks:
            ticker = stock.ticker
            try:
                today, prev_close = self._today(ticker)
            except BrokerError as exc:
                log.debug("%s: %s", ticker, exc)
                continue
            if today.empty:
                continue
            last = today.index[-1]
            seen = self.last_bar.get(ticker)
            if seen is not None and last <= seen:
                continue
            self.last_bar[ticker] = last
            self._refresh_position(ticker, today)
            if ticker in self.bought or last.time() >= self._scan_until:
                continue
            orr = opening_range(today, self.pick.open_time, self.pick.range_minutes)
            if orr is None:
                continue
            v = self._verdict(ticker)
            ev = evaluate(today, orr, self.contexts.get(ticker), self.market_ret60,
                          v.sentiment, v.relevance, self.pick.max_stop_pct,
                          self.pick.min_relevance)
            evaluations.append(dict(data=self.day.isoformat(), hora=f"{last:%H:%M}",
                                    ticker=ticker, preco=ev.price, stop=ev.stop,
                                    pontuacao=ev.score, eliminada=ev.block,
                                    pontos=ev.describe(), forca_relativa=ev.rs_margin))
            if ev.block is None and ev.score >= self.pick.min_score:
                candidates.append((stock, last, ev, orr, prev_close))
        self.journal.save_evaluations(evaluations)
        candidates.sort(key=lambda c: (-c[2].score, -c[2].rs_margin, c[0].ticker))
        if candidates:
            log.info("ranking %s: %s", f"{candidates[0][1]:%H:%M}", ", ".join(
                f"{c[0].ticker} {c[2].score}" for c in candidates))
        for cand in candidates:
            if cand[1].time() >= self.pick.entry_end:
                self._observe(*cand)
            else:
                self._handle_candidate(*cand)

    @property
    def _scan_until(self) -> time:
        return self.pick.observe_until or self.pick.entry_end

    def _observe(self, stock: Stock, bar_time: pd.Timestamp, ev: Evaluation, orr,
                 prev_close: float | None) -> None:
        """Depois de entry_end: registra (uma vez por dia) a ação que atingiria o gatilho,
        sem ordem; o resultado simulado sai no relatório do fim do dia."""
        ticker = stock.ticker
        if ticker in self.signaled:
            return
        v, spec = self._verdict(ticker), self.specs[ticker]
        stop = spec.round_price(ev.stop)
        self.seq += 1
        sid = f"{self.day:%Y%m%d}-{self.seq:02d}"
        score = f"pontuação {ev.score}/{SCORE_MAX} ({ev.describe()})"
        row = dict(id=sid, data=self.day.isoformat(), hora=f"{bar_time:%H:%M}", ticker=ticker,
                   noticia=v.sentiment, relevancia=v.relevance, preco_sinal=ev.price,
                   faixa_max=orr.high, faixa_min=orr.low, fech_anterior=prev_close,
                   qtd=self._quantity(ev.price, stop, spec, self.pick.max_total), stop=stop,
                   acao="observacao",
                   motivo=f"{score}; depois das {self.pick.entry_end:%H:%M}, sem ordem")
        self.signaled[ticker] = sid
        log.info("%s %s observação (sem ordem): %s", ticker, f"{bar_time:%H:%M}", score)
        self.journal.signal(row)

    def _verdict(self, ticker: str) -> Verdict:
        return self.verdicts.get(ticker, Verdict(UNKNOWN, "baixa", "notícias não carregadas"))

    def _quantity(self, price: float, stop: float, spec: SymbolSpec, available: float) -> int:
        qty = position_size(price, spec.volume_step, self.pick.budget_per_position, available)
        return cap_by_risk(qty, price, stop, spec.volume_step,
                           self.pick.max_risk_pct * self.pick.max_total)

    def _handle_candidate(self, stock: Stock, bar_time: pd.Timestamp, ev: Evaluation, orr,
                          prev_close: float | None) -> None:
        """Compra a candidata se houver capital; senão registra (uma vez por dia) e ela
        continua concorrendo nas próximas barras, se o capital for liberado."""
        ticker, v, spec = stock.ticker, self._verdict(stock.ticker), self.specs[stock.ticker]
        stop = spec.round_price(ev.stop)
        available = self.pick.max_total - self._exposure()
        qty = self._quantity(ev.price, stop, spec, available)
        if ticker in self.signaled:
            sid = self.signaled[ticker]
        else:
            self.seq += 1
            sid = f"{self.day:%Y%m%d}-{self.seq:02d}"
        score = f"pontuação {ev.score}/{SCORE_MAX} ({ev.describe()})"
        row = dict(id=sid, data=self.day.isoformat(), hora=f"{bar_time:%H:%M}", ticker=ticker,
                   noticia=v.sentiment, relevancia=v.relevance, preco_sinal=ev.price,
                   faixa_max=orr.high, faixa_min=orr.low, fech_anterior=prev_close, qtd=qty,
                   stop=stop)
        if self.halted:
            reason = self.halted
        elif qty < spec.volume_min:
            reason = (f"sem capital ou risco acima de {self.pick.max_risk_pct:.0%} (sobram "
                      f"R$ {available:,.0f}, 1 lote custa R$ {ev.price * spec.volume_step:,.0f})")
        else:
            reason = None
        if reason is None:
            try:
                if self.dry_run:
                    price, order = self.broker.last_price(ticker, Side.BUY), "simulada"
                else:
                    res = self.broker.market_order(ticker, Side.BUY, qty, sl=stop,
                                                   comment="stocker picking")
                    price, order = res.price, res.order_id
                row.update(acao="compra", motivo=score, preco_entrada=price, ordem=order)
                self.bought[ticker] = dict(row)
                self.signaled[ticker] = sid
                log.info("%s %s compra %d a %.2f, stop %.2f | %s | notícia %s/%s: %s",
                         "[SIMULADO]" if self.dry_run else "[ORDEM]", ticker, qty, price, stop,
                         score, v.sentiment, v.relevance, v.reason)
                self.journal.signal(row)
                return
            except BrokerError as exc:
                reason = f"ordem recusada: {exc}"
        if ticker in self.signaled:
            return  # já registrada hoje; segue concorrendo
        self.signaled[ticker] = sid
        # registro: quantidade de referência (sem outras posições), para comparar depois
        row["qtd"] = self._quantity(ev.price, stop, spec, self.pick.max_total)
        row.update(acao="registro", motivo=f"{score}; {reason}")
        log.info("%s %s não comprada: %s; %s", ticker, f"{bar_time:%H:%M}", score, reason)
        self.journal.signal(row)

    # -- fim do dia -------------------------------------------------------------------

    def _report(self) -> None:
        rows = self.journal.signals_of(self.day)
        total_sim = total_real = total_obs = 0.0
        for row in rows:
            ticker = row["ticker"]
            out = {k: row[k] for k in ("id", "data", "ticker", "noticia", "relevancia", "acao")}
            spec = self.specs.get(ticker)
            qty = int(row["qtd"] or 0) or int(spec.volume_step if spec else 100)
            out["qtd"] = qty
            signal_bar = pd.Timestamp(f"{row['data']} {row['hora']}")
            try:
                today, _ = self._today(ticker)
                sim = simulate_trade(today, signal_bar, row["stop"], self.pick.flatten_at)
            except BrokerError as exc:
                log.error("%s: sem barras para o resultado simulado: %s", ticker, exc)
                sim = None
            if sim:
                entry, ex = sim
                out.update(entrada_sim=entry, saida_sim=ex.price, hora_saida_sim=f"{ex.time:%H:%M}",
                           motivo_saida_sim=ex.reason, resultado_sim=(ex.price - entry) * qty)
                if row["acao"] == "compra":
                    total_sim += (ex.price - entry) * qty
                elif row["acao"] == "observacao":
                    total_obs += (ex.price - entry) * qty
            if row["acao"] == "compra" and not self.dry_run:
                real = self._real_result(ticker, signal_bar)
                if real:
                    out.update(real)
                    total_real += real["resultado_real"]
            self.journal.result(out)
        bought = sum(r["acao"] == "compra" for r in rows)
        log.info("fim do dia: %d sinais, %d compras; resultado das compras: simulado R$ %.2f%s",
                 len(rows), bought, total_sim,
                 "" if self.dry_run else f", real R$ {total_real:.2f}")
        observed = sum(r["acao"] == "observacao" for r in rows)
        if observed:
            log.info("depois das %s (sem ordem): %d sinais, resultado simulado R$ %.2f",
                     f"{self.pick.entry_end:%H:%M}", observed, total_obs)
        self._save_bars()
        self._backup()

    def _save_bars(self) -> None:
        """Barras M5 do dia de todo o universo, para testar outras regras depois."""
        saved = 0
        for stock in self.stocks:
            try:
                today, _ = self._today(stock.ticker)
            except BrokerError as exc:
                log.warning("%s: barras do dia não gravadas: %s", stock.ticker, exc)
                continue
            self.journal.save_bars(stock.ticker, today)
            saved += len(today)
        log.info("%d barras M5 do dia gravadas", saved)

    def _backup(self) -> None:
        if not self.pick.backup_dir:
            return
        try:
            log.info("backup do diário em %s", self.journal.backup(self.pick.backup_dir))
        except OSError as exc:
            log.error("backup do diário falhou: %s", exc)

    def _real_result(self, ticker: str, since: pd.Timestamp) -> dict | None:
        try:
            deals = self.broker.deals(ticker, since)
        except (BrokerError, NotImplementedError) as exc:
            log.error("%s: sem histórico de negócios: %s", ticker, exc)
            return None
        buys = [d for d in deals if d.side is Side.BUY and not d.is_exit]
        sells = [d for d in deals if d.side is Side.SELL and d.is_exit]
        if not buys or not sells:
            return None
        qty_in = sum(d.volume for d in buys)
        qty_out = sum(d.volume for d in sells)
        entry = sum(d.price * d.volume for d in buys) / qty_in
        exit_ = sum(d.price * d.volume for d in sells) / qty_out
        return dict(entrada_real=entry, saida_real=exit_,
                    hora_saida_real=f"{sells[-1].time:%H:%M}",
                    motivo_saida_real="stop" if any(d.by_stop for d in sells) else "zeragem",
                    resultado_real=(exit_ - entry) * min(qty_in, qty_out))
