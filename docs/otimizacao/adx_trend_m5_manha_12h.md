# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados/win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: comprado e vendido
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–12:00, zeragem 12:30
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 651 | R$ 10,050.80 | 41% | 1.36 | R$ 1,587.20 | 1.72 |
| parâmetros fixos do config | 374 | R$ 6,647.20 | 40% | 1.37 | R$ 1,215.40 | 1.35 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=10, adx_min=35, atr_mult=4.0 | 1.04 | 69 | R$ 206.00 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.59 | 76 | R$ 1,179.80 |
| 12/2024–02/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.79 | 70 | R$ 1,592.40 |
| 03/2025–05/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 2.45 | 61 | R$ 1,225.20 |
| 06/2025–08/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 2.03 | 87 | R$ 29.40 |
| 09/2025–11/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 2.30 | 68 | R$ 188.00 |
| 12/2025–02/2026 | adx_period=10, adx_min=30, atr_mult=2.0 | 2.63 | 90 | R$ 1,222.20 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=1.5 | 2.19 | 48 | R$ 1,666.20 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 1.95 | 45 | R$ -668.00 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=1.5 | 1.35 | 37 | R$ 3,409.60 |

## Fora da amostra por ano

| ano | operações | resultado | acerto |
|---|---|---|---|
| 2024 | 160 | R$ 1,560.40 | 41% |
| 2025 | 304 | R$ 3,391.00 | 43% |
| 2026 | 187 | R$ 5,099.40 | 37% |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=1.5 | 523 | R$ 7,446.00 | 39% | 1.34 | R$ 1,665.00 | 1.22 |
| adx_period=20, adx_min=30, atr_mult=2.0 | 523 | R$ 6,895.80 | 38% | 1.28 | R$ 1,468.60 | 1.06 |
| adx_period=10, adx_min=35, atr_mult=4.0 | 1072 | R$ 10,068.80 | 41% | 1.17 | R$ 2,600.00 | 1.04 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 525 | R$ 6,507.20 | 41% | 1.23 | R$ 1,495.20 | 0.98 |
| adx_period=10, adx_min=35, atr_mult=1.5 | 1107 | R$ 7,330.60 | 39% | 1.16 | R$ 3,648.20 | 0.92 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 820 | R$ 6,311.20 | 37% | 1.18 | R$ 2,282.80 | 0.89 |
| adx_period=10, adx_min=35, atr_mult=3.0 | 1087 | R$ 8,004.80 | 40% | 1.14 | R$ 3,416.40 | 0.83 |
| adx_period=10, adx_min=35, atr_mult=2.0 | 1104 | R$ 6,649.40 | 38% | 1.13 | R$ 3,331.00 | 0.76 |
| adx_period=10, adx_min=40, atr_mult=4.0 | 789 | R$ 6,471.80 | 40% | 1.14 | R$ 2,256.00 | 0.75 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 293 | R$ 3,497.00 | 39% | 1.28 | R$ 2,145.80 | 0.73 |
