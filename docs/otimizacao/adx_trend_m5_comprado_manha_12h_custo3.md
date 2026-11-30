# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: só comprado
- Custo: R$ 3.00 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–12:00, zeragem 12:30
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 247 | R$ 3,634.40 | 36% | 1.31 | R$ 1,504.20 | 0.97 |
| parâmetros fixos do config | 188 | R$ 6,018.60 | 44% | 1.72 | R$ 869.00 | 1.68 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=20, adx_min=30, atr_mult=2.0 | 1.05 | 18 | R$ -432.20 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.24 | 40 | R$ -445.40 |
| 12/2024–02/2025 | adx_period=28, adx_min=25, atr_mult=1.5 | 0.55 | 17 | R$ -313.00 |
| 03/2025–05/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 0.62 | 34 | R$ 624.80 |
| 06/2025–08/2025 | adx_period=20, adx_min=35, atr_mult=1.5 | 1.36 | 10 | R$ 468.40 |
| 09/2025–11/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 1.99 | 39 | R$ 644.20 |
| 12/2025–02/2026 | adx_period=14, adx_min=30, atr_mult=3.0 | 2.54 | 32 | R$ 437.80 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.99 | 24 | R$ 1,382.60 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.57 | 19 | R$ 168.60 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.28 | 14 | R$ 1,098.60 |

## Fora da amostra por ano

| ano | operações | resultado | acerto |
|---|---|---|---|
| 2024 | 62 | R$ -923.40 | 31% |
| 2025 | 110 | R$ 1,596.40 | 37% |
| 2026 | 75 | R$ 2,961.40 | 39% |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=2.0 | 265 | R$ 7,482.40 | 43% | 1.63 | R$ 1,051.20 | 1.52 |
| adx_period=20, adx_min=30, atr_mult=1.5 | 266 | R$ 6,531.00 | 43% | 1.62 | R$ 810.80 | 1.46 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 266 | R$ 7,404.40 | 46% | 1.55 | R$ 1,429.40 | 1.43 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 266 | R$ 6,675.00 | 45% | 1.47 | R$ 1,763.00 | 1.27 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 151 | R$ 3,539.40 | 46% | 1.59 | R$ 972.40 | 1.04 |
| adx_period=10, adx_min=35, atr_mult=1.5 | 564 | R$ 5,397.60 | 40% | 1.23 | R$ 2,167.60 | 0.91 |
| adx_period=10, adx_min=35, atr_mult=4.0 | 549 | R$ 6,520.40 | 40% | 1.21 | R$ 1,878.80 | 0.87 |
| adx_period=20, adx_min=35, atr_mult=3.0 | 150 | R$ 3,355.40 | 47% | 1.42 | R$ 1,022.00 | 0.87 |
| adx_period=10, adx_min=40, atr_mult=2.0 | 431 | R$ 5,316.60 | 36% | 1.24 | R$ 1,370.60 | 0.87 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 442 | R$ 4,877.00 | 37% | 1.25 | R$ 1,878.00 | 0.86 |
