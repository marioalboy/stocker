# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: só comprado
- Custo: R$ 3.00 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–17:00, zeragem 17:45
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 289 | R$ 2,924.60 | 39% | 1.20 | R$ 1,703.40 | 0.72 |
| parâmetros fixos do config | 286 | R$ 6,774.20 | 42% | 1.54 | R$ 869.00 | 1.65 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=20, adx_min=30, atr_mult=3.0 | 1.15 | 28 | R$ 508.40 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=4.0 | 1.74 | 56 | R$ -1,302.40 |
| 12/2024–02/2025 | adx_period=20, adx_min=25, atr_mult=3.0 | 0.71 | 38 | R$ 655.80 |
| 03/2025–05/2025 | adx_period=28, adx_min=25, atr_mult=3.0 | 1.51 | 23 | R$ 7.00 |
| 06/2025–08/2025 | adx_period=28, adx_min=30, atr_mult=3.0 | 1.71 | 13 | R$ -45.60 |
| 09/2025–11/2025 | adx_period=20, adx_min=35, atr_mult=1.5 | 1.85 | 20 | R$ 716.60 |
| 12/2025–02/2026 | adx_period=20, adx_min=35, atr_mult=1.5 | 2.40 | 20 | R$ 369.60 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.66 | 33 | R$ 553.60 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.13 | 30 | R$ 474.80 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.17 | 28 | R$ 986.80 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=2.0 | 406 | R$ 8,648.00 | 40% | 1.49 | R$ 901.20 | 1.52 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 399 | R$ 9,950.60 | 42% | 1.48 | R$ 1,275.40 | 1.50 |
| adx_period=20, adx_min=30, atr_mult=1.5 | 411 | R$ 7,140.20 | 42% | 1.45 | R$ 979.00 | 1.39 |
| adx_period=20, adx_min=35, atr_mult=3.0 | 226 | R$ 6,899.20 | 44% | 1.61 | R$ 848.20 | 1.35 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 240 | R$ 4,810.60 | 44% | 1.54 | R$ 1,445.40 | 1.23 |
| adx_period=20, adx_min=35, atr_mult=4.0 | 224 | R$ 6,409.80 | 45% | 1.52 | R$ 1,277.60 | 1.19 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 394 | R$ 8,131.60 | 40% | 1.36 | R$ 1,494.60 | 1.17 |
| adx_period=20, adx_min=35, atr_mult=2.0 | 234 | R$ 4,272.40 | 42% | 1.42 | R$ 1,305.80 | 0.99 |
| adx_period=28, adx_min=35, atr_mult=1.5 | 104 | R$ 2,536.40 | 41% | 1.67 | R$ 562.40 | 0.93 |
| adx_period=28, adx_min=30, atr_mult=3.0 | 174 | R$ 4,102.40 | 40% | 1.44 | R$ 1,435.40 | 0.89 |
