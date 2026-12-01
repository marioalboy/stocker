"""Diário do stock picking em SQLite: um arquivo (diario/stocker.db) com tudo o que a
análise depois de algumas semanas na demo vai precisar.

Tabelas:
- universo: ações do dia (carteira do Ibovespa) com nome e código CVM;
- noticias: cada notícia usada (fonte, horário, título, link);
- classificacoes: o que o Claude recebeu e respondeu (sentimento, relevância, motivo,
  prompt, resposta, modelo, effort, tokens);
- sinais: cada rompimento da faixa de abertura, comprado ou só registrado (e por quê);
- resultados: no fim do dia, resultado real (ordens na demo) e simulado de cada sinal;
- barras: barras M5 do dia de cada ação do universo (para testar outras regras depois).

`stocker diario exportar` gera CSVs para o Excel; `stocker diario backup` copia o banco.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path

import pandas as pd

SCHEMA = """
CREATE TABLE IF NOT EXISTS universo (
    data TEXT, ticker TEXT, nome TEXT, cvm_code INTEGER, so_ticker INTEGER,
    PRIMARY KEY (data, ticker));
CREATE TABLE IF NOT EXISTS noticias (
    id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, ticker TEXT, fonte TEXT,
    publicada TEXT, titulo TEXT, link TEXT, so_data INTEGER);
CREATE INDEX IF NOT EXISTS noticias_dia ON noticias (data, ticker);
CREATE TABLE IF NOT EXISTS classificacoes (
    data TEXT, ticker TEXT, sentimento TEXT, relevancia TEXT, motivo TEXT,
    n_noticias INTEGER, modelo TEXT, effort TEXT, prompt TEXT, resposta TEXT,
    tokens_entrada INTEGER, tokens_saida INTEGER, criado_em TEXT,
    PRIMARY KEY (data, ticker));
CREATE TABLE IF NOT EXISTS sinais (
    id TEXT PRIMARY KEY, data TEXT, hora TEXT, ticker TEXT, noticia TEXT, relevancia TEXT,
    preco_sinal REAL, faixa_max REAL, faixa_min REAL, fech_anterior REAL, acao TEXT,
    motivo TEXT, qtd INTEGER, preco_entrada REAL, stop REAL, ordem TEXT);
CREATE TABLE IF NOT EXISTS resultados (
    id TEXT PRIMARY KEY, data TEXT, ticker TEXT, noticia TEXT, relevancia TEXT, acao TEXT,
    qtd INTEGER, entrada_sim REAL, saida_sim REAL, hora_saida_sim TEXT,
    motivo_saida_sim TEXT, resultado_sim REAL, entrada_real REAL, saida_real REAL,
    hora_saida_real TEXT, motivo_saida_real TEXT, resultado_real REAL);
CREATE TABLE IF NOT EXISTS barras (
    ticker TEXT, hora TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL,
    PRIMARY KEY (ticker, hora));
CREATE TABLE IF NOT EXISTS avaliacoes (
    data TEXT, hora TEXT, ticker TEXT, preco REAL, stop REAL, pontuacao INTEGER,
    eliminada TEXT, pontos TEXT, forca_relativa REAL,
    PRIMARY KEY (data, hora, ticker));
"""

TABLES = ("universo", "noticias", "classificacoes", "sinais", "resultados", "barras",
          "avaliacoes")
DB_NAME = "stocker.db"


class Journal:
    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / DB_NAME
        # check_same_thread=False: as classificações rodam em threads, mas a gravação é
        # sempre feita depois, na thread principal.
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")  # leitura (análise) junto com o robô
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def _insert(self, table: str, row: dict, replace: bool = False) -> None:
        cols = list(row)
        verb = "INSERT OR REPLACE" if replace else "INSERT"
        with self.db:
            self.db.execute(f"{verb} INTO {table} ({', '.join(cols)}) "
                            f"VALUES ({', '.join('?' for _ in cols)})", [row[c] for c in cols])

    # -- universo e notícias --------------------------------------------------------------

    def save_universe(self, day: date, stocks) -> None:
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO universo VALUES (?, ?, ?, ?, ?)",
                [(day.isoformat(), s.ticker, s.name, s.cvm_code, int(s.ticker_only))
                 for s in stocks])

    def save_news(self, day: date, ticker: str, items, verdict, model: str, effort: str) -> None:
        """Notícias e classificação de uma ação no dia (substitui uma tentativa anterior)."""
        d = day.isoformat()
        with self.db:
            self.db.execute("DELETE FROM noticias WHERE data = ? AND ticker = ?", (d, ticker))
            self.db.executemany(
                "INSERT INTO noticias (data, ticker, fonte, publicada, titulo, link, so_data) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(d, ticker, i.source, i.published.isoformat(), i.title, i.link, int(i.date_only))
                 for i in items])
            self.db.execute(
                "INSERT OR REPLACE INTO classificacoes VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (d, ticker, verdict.sentiment, verdict.relevance, verdict.reason, len(items),
                 model if verdict.prompt else None, effort if verdict.prompt else None,
                 verdict.prompt, verdict.raw, verdict.input_tokens, verdict.output_tokens,
                 datetime.now().isoformat(timespec="seconds")))

    def load_verdicts(self, day: date) -> dict[str, dict] | None:
        """Classificações do dia, se todas deram certo (senão o robô tenta de novo)."""
        rows = self.db.execute("SELECT ticker, sentimento, relevancia, motivo FROM classificacoes "
                               "WHERE data = ?", (day.isoformat(),)).fetchall()
        if not rows or any(r["sentimento"] == "indefinida" for r in rows):
            return None
        return {r["ticker"]: {"sentiment": r["sentimento"], "relevance": r["relevancia"],
                              "reason": r["motivo"]} for r in rows}

    # -- sinais e resultados --------------------------------------------------------------

    def signal(self, row: dict) -> None:
        self._insert("sinais", row, replace=True)

    def result(self, row: dict) -> None:
        self._insert("resultados", row, replace=True)

    def signals_of(self, day: date) -> list[dict]:
        rows = self.db.execute("SELECT * FROM sinais WHERE data = ? ORDER BY id",
                               (day.isoformat(),)).fetchall()
        return [dict(r) for r in rows]

    def results_done(self, day: date) -> bool:
        return self.db.execute("SELECT 1 FROM resultados WHERE data = ? LIMIT 1",
                               (day.isoformat(),)).fetchone() is not None

    def save_evaluations(self, rows: list[dict]) -> None:
        """Avaliação de cada ação a cada barra (para calibrar os pesos depois)."""
        if not rows:
            return
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO avaliacoes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [(r["data"], r["hora"], r["ticker"], r["preco"], r["stop"], r["pontuacao"],
                  r["eliminada"], r["pontos"], r["forca_relativa"]) for r in rows])

    def save_bars(self, ticker: str, bars: pd.DataFrame) -> None:
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO barras VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(ticker, t.isoformat(sep=" "), float(r.open), float(r.high), float(r.low),
                  float(r.close), float(r.volume)) for t, r in bars.iterrows()])

    def table(self, name: str) -> pd.DataFrame:
        if name not in TABLES:
            raise ValueError(f"tabela desconhecida: {name}")
        return pd.read_sql_query(f"SELECT * FROM {name}", self.db)

    # -- saída ----------------------------------------------------------------------------

    def export_csv(self, out_dir: str | Path) -> list[Path]:
        """Uma planilha por tabela, no formato do Excel em português (";" e vírgula)."""
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        paths = []
        for name in TABLES:
            path = out / f"{name}.csv"
            self.table(name).to_csv(path, sep=";", decimal=",", index=False,
                                    encoding="utf-8-sig")
            paths.append(path)
        return paths

    def backup(self, dest_dir: str | Path) -> Path:
        """Cópia consistente do banco (mesmo com o robô gravando) para `dest_dir`."""
        dest = Path(dest_dir)
        dest.mkdir(parents=True, exist_ok=True)
        target = dest / DB_NAME
        tmp = target.with_suffix(".db.tmp")
        out = sqlite3.connect(tmp)
        try:
            self.db.backup(out)
        finally:
            out.close()
        tmp.replace(target)  # o app do Drive nunca vê um arquivo pela metade
        return target
