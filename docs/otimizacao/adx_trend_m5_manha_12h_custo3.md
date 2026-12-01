# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados/win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: comprado e vendido
- Custo: R$ 3.00 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–12:00, zeragem 12:30
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 652 | R$ 6,853.40 | 40% | 1.22 | R$ 1,835.80 | 1.16 |
| parâmetros fixos do config | 374 | R$ 5,525.20 | 39% | 1.29 | R$ 1,319.60 | 1.12 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=10, adx_min=35, atr_mult=4.0 | 0.65 | 69 | R$ -1.00 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=4.0 | 1.07 | 77 | R$ -292.60 |
| 12/2024–02/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.26 | 70 | R$ 1,382.40 |
| 03/2025–05/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.95 | 61 | R$ 1,042.20 |
| 06/2025–08/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.58 | 87 | R$ -231.60 |
| 09/2025–11/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 1.89 | 68 | R$ -16.00 |
| 12/2025–02/2026 | adx_period=10, adx_min=30, atr_mult=2.0 | 2.17 | 90 | R$ 952.20 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=1.5 | 1.91 | 48 | R$ 1,522.20 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 1.72 | 45 | R$ -803.00 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=1.5 | 1.09 | 37 | R$ 3,298.60 |

## Fora da amostra por ano

| ano | operações | resultado | acerto |
|---|---|---|---|
| 2024 | 161 | R$ -164.00 | 40% |
| 2025 | 304 | R$ 2,479.00 | 41% |
| 2026 | 187 | R$ 4,538.40 | 37% |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=1.5 | 523 | R$ 5,877.00 | 38% | 1.26 | R$ 2,141.00 | 0.96 |
| adx_period=20, adx_min=30, atr_mult=2.0 | 523 | R$ 5,326.80 | 38% | 1.21 | R$ 1,901.00 | 0.82 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 525 | R$ 4,932.20 | 41% | 1.17 | R$ 1,833.80 | 0.74 |
| adx_period=10, adx_min=35, atr_mult=4.0 | 1072 | R$ 6,852.80 | 40% | 1.11 | R$ 3,293.00 | 0.70 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 293 | R$ 2,618.00 | 39% | 1.20 | R$ 2,562.40 | 0.55 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 820 | R$ 3,851.20 | 37% | 1.11 | R$ 2,570.80 | 0.54 |
| adx_period=10, adx_min=35, atr_mult=1.5 | 1107 | R$ 4,009.60 | 38% | 1.08 | R$ 3,960.20 | 0.50 |
| adx_period=10, adx_min=35, atr_mult=3.0 | 1087 | R$ 4,743.80 | 39% | 1.08 | R$ 3,719.40 | 0.49 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 525 | R$ 3,178.80 | 40% | 1.10 | R$ 2,620.20 | 0.47 |
| adx_period=10, adx_min=40, atr_mult=4.0 | 789 | R$ 4,104.80 | 40% | 1.09 | R$ 2,415.00 | 0.47 |
