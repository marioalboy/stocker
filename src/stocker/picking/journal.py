"""Diário do stock picking, em CSV para abrir no Excel (separador ";" e vírgula decimal):

- noticias.csv: classificação de cada ação no dia, com as manchetes usadas;
- sinais.csv: cada rompimento da faixa de abertura, comprado ou só registrado (e por quê);
- resultados.csv: no fim do dia, o resultado de cada sinal: real (ordens na demo) e
  simulado pelas barras (inclusive dos sinais não comprados, para comparar).

Ler no pandas: pd.read_csv(arquivo, sep=";", decimal=",").
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

NEWS_FIELDS = ["data", "ticker", "noticia", "relevancia", "motivo", "n_noticias", "manchetes"]
SIGNAL_FIELDS = ["id", "data", "hora", "ticker", "noticia", "relevancia", "preco_sinal",
                 "faixa_max", "faixa_min", "fech_anterior", "acao", "motivo", "qtd",
                 "preco_entrada", "stop", "ordem"]
RESULT_FIELDS = ["id", "data", "ticker", "noticia", "relevancia", "acao", "qtd",
                 "entrada_sim", "saida_sim", "hora_saida_sim", "motivo_saida_sim", "resultado_sim",
                 "entrada_real", "saida_real", "hora_saida_real", "motivo_saida_real",
                 "resultado_real"]


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.2f}".replace(".", ",")
    return str(value)


@dataclass
class Journal:
    directory: Path

    def __post_init__(self):
        self.directory = Path(self.directory)

    def _append(self, name: str, fields: list[str], row: dict) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / name
        new = not path.exists()
        # utf-8-sig: o Excel reconhece os acentos
        with open(path, "a", newline="", encoding="utf-8-sig" if new else "utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, delimiter=";")
            if new:
                writer.writeheader()
            writer.writerow({k: _fmt(row.get(k)) for k in fields})

    def news(self, row: dict) -> None:
        self._append("noticias.csv", NEWS_FIELDS, row)

    def signal(self, row: dict) -> None:
        self._append("sinais.csv", SIGNAL_FIELDS, row)

    def result(self, row: dict) -> None:
        self._append("resultados.csv", RESULT_FIELDS, row)

    def signals_of(self, day: date) -> list[dict]:
        """Sinais já gravados no dia (para retomar depois de reiniciar o robô)."""
        path = self.directory / "sinais.csv"
        if not path.exists():
            return []
        with open(path, newline="", encoding="utf-8-sig") as fh:
            return [r for r in csv.DictReader(fh, delimiter=";") if r["data"] == day.isoformat()]

    def results_done(self, day: date) -> bool:
        path = self.directory / "resultados.csv"
        if not path.exists():
            return False
        with open(path, newline="", encoding="utf-8-sig") as fh:
            return any(r["data"] == day.isoformat() for r in csv.DictReader(fh, delimiter=";"))

    # cache das classificações: reiniciar o robô no meio do dia não chama a API de novo
    def _cache(self, day: date) -> Path:
        return self.directory / "cache" / f"noticias-{day.isoformat()}.json"

    def load_verdicts(self, day: date) -> dict | None:
        path = self._cache(day)
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def save_verdicts(self, day: date, verdicts: dict) -> None:
        path = self._cache(day)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(verdicts, ensure_ascii=False, indent=1), encoding="utf-8")


def parse_number(text: str) -> float | None:
    return float(text.replace(",", ".")) if text else None
