# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: só comprado
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–12:30, zeragem 13:30
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 306 | R$ 4,426.00 | 37% | 1.33 | R$ 1,460.80 | 1.14 |
| parâmetros fixos do config | 200 | R$ 5,842.40 | 43% | 1.67 | R$ 796.20 | 1.65 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.56 | 38 | R$ 100.00 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.84 | 40 | R$ -506.20 |
| 12/2024–02/2025 | adx_period=28, adx_min=25, atr_mult=1.5 | 0.82 | 17 | R$ -234.80 |
| 03/2025–05/2025 | adx_period=10, adx_min=35, atr_mult=1.5 | 1.09 | 37 | R$ 803.40 |
| 06/2025–08/2025 | adx_period=14, adx_min=40, atr_mult=1.5 | 1.62 | 18 | R$ -327.40 |
| 09/2025–11/2025 | adx_period=14, adx_min=30, atr_mult=1.5 | 2.17 | 42 | R$ 973.00 |
| 12/2025–02/2026 | adx_period=10, adx_min=30, atr_mult=1.5 | 2.86 | 53 | R$ 1,431.00 |
| 03/2026–05/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.98 | 24 | R$ 890.20 |
| 06/2026–08/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.49 | 22 | R$ 373.40 |
| 09/2026–11/2026 | adx_period=20, adx_min=30, atr_mult=2.0 | 2.26 | 15 | R$ 923.40 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=2.0 | 281 | R$ 7,741.80 | 42% | 1.62 | R$ 1,007.00 | 1.56 |
| adx_period=20, adx_min=30, atr_mult=1.5 | 282 | R$ 7,114.00 | 43% | 1.64 | R$ 871.60 | 1.54 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 282 | R$ 7,601.20 | 44% | 1.52 | R$ 1,304.20 | 1.42 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 160 | R$ 4,502.20 | 46% | 1.74 | R$ 835.80 | 1.29 |
| adx_period=10, adx_min=35, atr_mult=1.5 | 607 | R$ 7,347.20 | 40% | 1.30 | R$ 2,181.00 | 1.18 |
| adx_period=20, adx_min=30, atr_mult=4.0 | 281 | R$ 6,364.00 | 42% | 1.41 | R$ 1,579.40 | 1.17 |
| adx_period=20, adx_min=35, atr_mult=3.0 | 159 | R$ 4,471.80 | 47% | 1.55 | R$ 893.80 | 1.12 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 468 | R$ 6,375.00 | 37% | 1.32 | R$ 1,614.80 | 1.10 |
| adx_period=20, adx_min=35, atr_mult=2.0 | 160 | R$ 3,679.60 | 45% | 1.50 | R$ 1,022.00 | 1.00 |
| adx_period=20, adx_min=35, atr_mult=4.0 | 158 | R$ 4,094.40 | 46% | 1.48 | R$ 930.80 | 1.00 |
