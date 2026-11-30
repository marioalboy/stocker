"""Baixa os dados do estudo de swing: diário do Ibovespa e do BOVA11 (Yahoo Finance) e
CDI diário (Banco Central, série SGS 12).

Precisa de `yfinance` e `requests`; para não misturar com o ambiente do robô, use um
ambiente separado:
    python -m venv .venv-dados
    .venv-dados\\Scripts\\pip install yfinance
    .venv-dados\\Scripts\\python scripts\\baixar_dados_swing.py dados\\swing

Cuidados com os dados (verificados em 30/11/2026):
- Ibovespa no Yahoo: a abertura é o fechamento anterior em ~68% dos dias, então saltos
  na abertura não aparecem (stop simulado fica otimista). Use desde 2000.
- BOVA11 no Yahoo: máxima = mínima em 2008-2012; use desde 2013. Bate com o MT5.
"""

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

out = Path(sys.argv[1] if len(sys.argv) > 1 else "dados/swing")
out.mkdir(parents=True, exist_ok=True)

for ticker, name in [("^BVSP", "ibov_d1.csv"), ("BOVA11.SA", "bova11_d1.csv")]:
    df = yf.download(ticker, period="max", interval="1d", auto_adjust=False, progress=False)
    if hasattr(df.columns, "levels"):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].dropna()
    df = df[(df["open"] > 0) & (df["close"] > 0)]
    df.index.name = "time"
    df.to_csv(out / name)
    print(f"{ticker}: {len(df)} dias -> {out / name}")

parts = []
for y0 in range(2000, date.today().year + 1, 10):
    url = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json"
           f"&dataInicial=01/01/{y0}&dataFinal=31/12/{min(y0 + 9, date.today().year)}")
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    parts.append(pd.DataFrame(r.json()))
cdi = pd.concat(parts)
cdi["time"] = pd.to_datetime(cdi["data"], format="%d/%m/%Y")
cdi["cdi"] = cdi["valor"].astype(float) / 100
cdi.drop_duplicates("time").set_index("time")[["cdi"]].sort_index().to_csv(out / "cdi.csv")
print(f"CDI: {len(cdi)} dias -> {out / 'cdi.csv'}")
