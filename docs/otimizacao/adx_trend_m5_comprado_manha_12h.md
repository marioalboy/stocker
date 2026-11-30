# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: só comprado
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–12:00, zeragem 12:30
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 264 | R$ 5,861.40 | 38% | 1.50 | R$ 1,342.20 | 1.47 |
| parâmetros fixos do config | 188 | R$ 6,582.60 | 45% | 1.82 | R$ 701.00 | 1.83 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=20, adx_min=30, atr_mult=2.0 | 1.23 | 18 | R$ -378.20 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.55 | 40 | R$ -325.40 |
| 12/2024–02/2025 | adx_period=28, adx_min=25, atr_mult=1.5 | 0.80 | 17 | R$ -262.00 |
| 03/2025–05/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 0.94 | 34 | R$ 726.80 |
| 06/2025–08/2025 | adx_period=20, adx_min=35, atr_mult=1.5 | 1.49 | 10 | R$ 498.40 |
| 09/2025–11/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 2.25 | 39 | R$ 761.20 |
| 12/2025–02/2026 | adx_period=10, adx_min=30, atr_mult=4.0 | 2.79 | 49 | R$ 2,019.80 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 3.14 | 24 | R$ 1,454.60 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.72 | 19 | R$ 225.60 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.42 | 14 | R$ 1,140.60 |

## Fora da amostra por ano

| ano | operações | resultado | acerto |
|---|---|---|---|
| 2024 | 62 | R$ -737.40 | 32% |
| 2025 | 116 | R$ 2,521.40 | 40% |
| 2026 | 86 | R$ 4,077.40 | 41% |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=2.0 | 265 | R$ 8,277.40 | 44% | 1.73 | R$ 874.20 | 1.68 |
| adx_period=20, adx_min=30, atr_mult=1.5 | 266 | R$ 7,329.00 | 44% | 1.73 | R$ 747.80 | 1.64 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 266 | R$ 8,202.40 | 47% | 1.63 | R$ 1,282.40 | 1.58 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 266 | R$ 7,473.00 | 46% | 1.54 | R$ 1,604.00 | 1.41 |
| adx_period=10, adx_min=35, atr_mult=1.5 | 564 | R$ 7,089.60 | 40% | 1.32 | R$ 1,975.60 | 1.20 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 151 | R$ 3,992.40 | 46% | 1.69 | R$ 819.40 | 1.16 |
| adx_period=10, adx_min=35, atr_mult=4.0 | 549 | R$ 8,167.40 | 40% | 1.27 | R$ 1,773.80 | 1.09 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 442 | R$ 6,203.00 | 37% | 1.34 | R$ 1,734.00 | 1.09 |
| adx_period=10, adx_min=40, atr_mult=2.0 | 431 | R$ 6,609.60 | 37% | 1.31 | R$ 1,211.60 | 1.08 |
| adx_period=14, adx_min=30, atr_mult=3.0 | 498 | R$ 7,063.40 | 38% | 1.27 | R$ 2,412.60 | 1.00 |
