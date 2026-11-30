# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: só comprado
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–11:00, zeragem 12:00
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 233 | R$ 1,450.00 | 36% | 1.13 | R$ 2,281.20 | 0.44 |
| parâmetros fixos do config | 142 | R$ 6,264.20 | 45% | 2.02 | R$ 523.00 | 1.86 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=20, adx_min=30, atr_mult=3.0 | 1.20 | 15 | R$ -459.60 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.26 | 33 | R$ -156.00 |
| 12/2024–02/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 0.59 | 24 | R$ 710.80 |
| 03/2025–05/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 1.05 | 18 | R$ 1,087.20 |
| 06/2025–08/2025 | adx_period=14, adx_min=40, atr_mult=1.5 | 1.53 | 13 | R$ -273.40 |
| 09/2025–11/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 2.53 | 32 | R$ 830.00 |
| 12/2025–02/2026 | adx_period=14, adx_min=30, atr_mult=1.5 | 3.00 | 25 | R$ -152.00 |
| 03/2026–05/2026 | adx_period=10, adx_min=30, atr_mult=2.0 | 3.17 | 44 | R$ -1,590.20 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.53 | 18 | R$ 186.20 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.29 | 11 | R$ 1,267.00 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=2.0 | 200 | R$ 7,531.00 | 44% | 1.86 | R$ 731.40 | 1.65 |
| adx_period=20, adx_min=30, atr_mult=1.5 | 201 | R$ 6,672.40 | 44% | 1.87 | R$ 785.80 | 1.61 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 202 | R$ 7,066.00 | 47% | 1.68 | R$ 1,150.20 | 1.48 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 202 | R$ 6,536.80 | 47% | 1.60 | R$ 1,305.80 | 1.36 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 354 | R$ 5,949.40 | 38% | 1.43 | R$ 1,034.00 | 1.17 |
| adx_period=10, adx_min=40, atr_mult=2.0 | 351 | R$ 6,345.00 | 38% | 1.38 | R$ 924.80 | 1.15 |
| adx_period=10, adx_min=40, atr_mult=4.0 | 348 | R$ 6,221.60 | 41% | 1.31 | R$ 1,440.20 | 1.01 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 115 | R$ 3,216.60 | 44% | 1.71 | R$ 1,303.20 | 0.99 |
| adx_period=10, adx_min=35, atr_mult=4.0 | 464 | R$ 6,525.20 | 40% | 1.25 | R$ 1,779.60 | 0.98 |
| adx_period=10, adx_min=35, atr_mult=1.5 | 465 | R$ 4,893.80 | 39% | 1.26 | R$ 1,874.80 | 0.92 |
