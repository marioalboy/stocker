# Otimização walk-forward: `adx_trend` em WIN$AUTO (M15)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (33,635 barras)
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–17:00, zeragem 17:45
- Grade: 36 combinações válidas de 36; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 594 | R$ 1,674.40 | 39% | 1.05 | R$ 2,381.60 | 0.27 |
| parâmetros padrão da estratégia | 650 | R$ 1,540.00 | 38% | 1.04 | R$ 5,127.60 | 0.23 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=14, adx_min=30, atr_mult=3.0 | 0.75 | 49 | R$ 1,360.00 |
| 09/2024–11/2024 | adx_period=14, adx_min=30, atr_mult=3.0 | 0.91 | 41 | R$ -592.20 |
| 12/2024–02/2025 | adx_period=20, adx_min=30, atr_mult=1.5 | 0.87 | 21 | R$ 1,529.00 |
| 03/2025–05/2025 | adx_period=20, adx_min=30, atr_mult=1.5 | 2.25 | 23 | R$ -495.00 |
| 06/2025–08/2025 | adx_period=10, adx_min=25, atr_mult=3.0 | 1.74 | 108 | R$ 1,019.60 |
| 09/2025–11/2025 | adx_period=20, adx_min=30, atr_mult=1.5 | 1.68 | 15 | R$ -28.40 |
| 12/2025–02/2026 | adx_period=10, adx_min=25, atr_mult=4.0 | 1.87 | 100 | R$ -1,102.20 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=1.5 | 0.12 | 22 | R$ 25.80 |
| 06/2026–08/2026 | adx_period=14, adx_min=20, atr_mult=1.5 | 0.80 | 119 | R$ 1,383.20 |
| 09/2026–11/2026 | adx_period=14, adx_min=20, atr_mult=1.5 | 0.96 | 96 | R$ -1,425.40 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=10, adx_min=30, atr_mult=4.0 | 1074 | R$ 6,343.60 | 38% | 1.10 | R$ 4,800.40 | 0.60 |
| adx_period=10, adx_min=30, atr_mult=3.0 | 1079 | R$ 6,160.00 | 38% | 1.10 | R$ 4,850.00 | 0.59 |
| adx_period=10, adx_min=30, atr_mult=1.5 | 1116 | R$ 5,620.40 | 38% | 1.09 | R$ 5,092.60 | 0.58 |
| adx_period=10, adx_min=30, atr_mult=2.0 | 1098 | R$ 5,244.20 | 37% | 1.08 | R$ 4,998.80 | 0.51 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 310 | R$ 1,642.40 | 40% | 1.09 | R$ 3,552.00 | 0.29 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 310 | R$ 1,357.20 | 40% | 1.07 | R$ 3,459.20 | 0.23 |
| adx_period=20, adx_min=30, atr_mult=2.0 | 313 | R$ 1,028.60 | 40% | 1.06 | R$ 3,117.20 | 0.19 |
| adx_period=20, adx_min=30, atr_mult=1.5 | 314 | R$ 690.20 | 40% | 1.04 | R$ 2,978.40 | 0.13 |
| adx_period=14, adx_min=25, atr_mult=2.0 | 961 | R$ 1,181.40 | 37% | 1.02 | R$ 4,347.40 | 0.13 |
| adx_period=14, adx_min=25, atr_mult=1.5 | 971 | R$ 1,023.60 | 37% | 1.02 | R$ 4,042.60 | 0.11 |
