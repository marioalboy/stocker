# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: comprado e vendido
- Custo: R$ 3.00 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–17:00, zeragem 17:45
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 543 | R$ 2,577.60 | 41% | 1.09 | R$ 3,007.80 | 0.46 |
| parâmetros fixos do config | 559 | R$ 7,049.20 | 38% | 1.26 | R$ 1,817.00 | 1.25 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=10, adx_min=40, atr_mult=4.0 | 0.71 | 76 | R$ 462.00 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=4.0 | 1.69 | 116 | R$ 1,113.20 |
| 12/2024–02/2025 | adx_period=10, adx_min=35, atr_mult=4.0 | 1.44 | 118 | R$ 2,275.20 |
| 03/2025–05/2025 | adx_period=28, adx_min=25, atr_mult=3.0 | 1.91 | 38 | R$ -558.80 |
| 06/2025–08/2025 | adx_period=20, adx_min=40, atr_mult=3.0 | 2.09 | 15 | R$ 218.20 |
| 09/2025–11/2025 | adx_period=20, adx_min=40, atr_mult=4.0 | 2.15 | 17 | R$ -493.40 |
| 12/2025–02/2026 | adx_period=20, adx_min=35, atr_mult=1.5 | 1.83 | 34 | R$ -194.00 |
| 03/2026–05/2026 | adx_period=28, adx_min=35, atr_mult=1.5 | 1.41 | 14 | R$ 924.00 |
| 06/2026–08/2026 | adx_period=28, adx_min=35, atr_mult=1.5 | 1.74 | 18 | R$ -400.40 |
| 09/2026–11/2026 | adx_period=10, adx_min=40, atr_mult=3.0 | 1.37 | 97 | R$ -768.40 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=1.5 | 819 | R$ 6,668.20 | 37% | 1.20 | R$ 2,899.20 | 0.94 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 464 | R$ 4,892.20 | 38% | 1.25 | R$ 3,126.00 | 0.86 |
| adx_period=28, adx_min=35, atr_mult=1.5 | 179 | R$ 2,964.60 | 39% | 1.42 | R$ 1,071.60 | 0.84 |
| adx_period=28, adx_min=40, atr_mult=4.0 | 90 | R$ 2,673.80 | 47% | 1.54 | R$ 869.20 | 0.84 |
| adx_period=28, adx_min=40, atr_mult=3.0 | 90 | R$ 2,635.80 | 42% | 1.55 | R$ 808.80 | 0.82 |
| adx_period=20, adx_min=30, atr_mult=2.0 | 810 | R$ 5,828.60 | 37% | 1.15 | R$ 3,004.60 | 0.78 |
| adx_period=28, adx_min=35, atr_mult=4.0 | 174 | R$ 3,429.40 | 44% | 1.32 | R$ 1,244.60 | 0.76 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 793 | R$ 6,419.40 | 38% | 1.14 | R$ 2,926.20 | 0.75 |
| adx_period=20, adx_min=35, atr_mult=3.0 | 441 | R$ 4,903.20 | 39% | 1.20 | R$ 1,373.40 | 0.75 |
| adx_period=20, adx_min=35, atr_mult=4.0 | 438 | R$ 4,854.40 | 39% | 1.18 | R$ 1,640.40 | 0.71 |
