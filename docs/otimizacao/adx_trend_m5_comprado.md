# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: só comprado
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–17:00, zeragem 17:45
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 329 | R$ 2,600.40 | 38% | 1.17 | R$ 1,760.00 | 0.64 |
| parâmetros fixos do config | 286 | R$ 7,632.20 | 43% | 1.63 | R$ 827.00 | 1.86 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.45 | 66 | R$ -18.20 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=4.0 | 2.06 | 56 | R$ -1,134.40 |
| 12/2024–02/2025 | adx_period=20, adx_min=25, atr_mult=3.0 | 1.00 | 38 | R$ 769.80 |
| 03/2025–05/2025 | adx_period=28, adx_min=25, atr_mult=3.0 | 1.72 | 23 | R$ 76.00 |
| 06/2025–08/2025 | adx_period=28, adx_min=30, atr_mult=3.0 | 1.81 | 13 | R$ -6.60 |
| 09/2025–11/2025 | adx_period=20, adx_min=35, atr_mult=1.5 | 2.03 | 20 | R$ 776.60 |
| 12/2025–02/2026 | adx_period=20, adx_min=35, atr_mult=1.5 | 2.58 | 20 | R$ 429.60 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=1.5 | 2.88 | 33 | R$ 728.20 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=1.5 | 2.34 | 32 | R$ -91.40 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.36 | 28 | R$ 1,070.80 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=2.0 | 406 | R$ 9,866.00 | 42% | 1.58 | R$ 827.00 | 1.73 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 399 | R$ 11,147.60 | 43% | 1.55 | R$ 1,182.40 | 1.68 |
| adx_period=20, adx_min=30, atr_mult=1.5 | 411 | R$ 8,373.20 | 43% | 1.56 | R$ 937.00 | 1.63 |
| adx_period=20, adx_min=35, atr_mult=3.0 | 226 | R$ 7,577.20 | 45% | 1.70 | R$ 749.20 | 1.48 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 240 | R$ 5,530.60 | 45% | 1.65 | R$ 1,199.40 | 1.41 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 394 | R$ 9,313.60 | 41% | 1.42 | R$ 1,332.40 | 1.34 |
| adx_period=20, adx_min=35, atr_mult=4.0 | 224 | R$ 7,081.80 | 45% | 1.59 | R$ 1,148.60 | 1.31 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 731 | R$ 8,256.00 | 38% | 1.29 | R$ 1,433.60 | 1.20 |
| adx_period=20, adx_min=35, atr_mult=2.0 | 234 | R$ 4,974.40 | 44% | 1.51 | R$ 1,032.80 | 1.15 |
| adx_period=10, adx_min=35, atr_mult=1.5 | 1008 | R$ 8,756.40 | 39% | 1.23 | R$ 1,920.00 | 1.15 |
