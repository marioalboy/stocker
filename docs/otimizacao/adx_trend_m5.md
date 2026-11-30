# Otimização walk-forward: `adx_trend` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Operações: comprado e vendido
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–17:00, zeragem 17:45
- Grade: 80 combinações válidas de 80; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 614 | R$ 4,724.00 | 42% | 1.15 | R$ 2,839.80 | 0.81 |
| parâmetros fixos do config | 559 | R$ 8,726.20 | 39% | 1.34 | R$ 1,604.00 | 1.55 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | adx_period=10, adx_min=40, atr_mult=4.0 | 1.10 | 76 | R$ 690.00 |
| 09/2024–11/2024 | adx_period=10, adx_min=35, atr_mult=4.0 | 2.18 | 116 | R$ 1,461.20 |
| 12/2024–02/2025 | adx_period=10, adx_min=35, atr_mult=4.0 | 1.96 | 118 | R$ 2,629.20 |
| 03/2025–05/2025 | adx_period=10, adx_min=35, atr_mult=4.0 | 2.35 | 109 | R$ -242.00 |
| 06/2025–08/2025 | adx_period=20, adx_min=40, atr_mult=3.0 | 2.22 | 15 | R$ 263.20 |
| 09/2025–11/2025 | adx_period=20, adx_min=40, atr_mult=1.5 | 2.29 | 17 | R$ -127.80 |
| 12/2025–02/2026 | adx_period=20, adx_min=35, atr_mult=1.5 | 2.12 | 34 | R$ -92.00 |
| 03/2026–05/2026 | adx_period=28, adx_min=35, atr_mult=1.5 | 1.54 | 14 | R$ 966.00 |
| 06/2026–08/2026 | adx_period=28, adx_min=35, atr_mult=1.5 | 1.85 | 18 | R$ -346.40 |
| 09/2026–11/2026 | adx_period=10, adx_min=40, atr_mult=3.0 | 1.67 | 97 | R$ -477.40 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| adx_period=20, adx_min=30, atr_mult=1.5 | 819 | R$ 9,125.20 | 38% | 1.28 | R$ 2,225.40 | 1.29 |
| adx_period=20, adx_min=35, atr_mult=1.5 | 464 | R$ 6,284.20 | 40% | 1.34 | R$ 2,764.40 | 1.10 |
| adx_period=20, adx_min=30, atr_mult=2.0 | 810 | R$ 8,258.60 | 38% | 1.22 | R$ 2,341.40 | 1.10 |
| adx_period=20, adx_min=30, atr_mult=3.0 | 793 | R$ 8,798.40 | 38% | 1.20 | R$ 2,246.40 | 1.04 |
| adx_period=28, adx_min=35, atr_mult=1.5 | 179 | R$ 3,501.60 | 39% | 1.52 | R$ 978.60 | 0.99 |
| adx_period=10, adx_min=40, atr_mult=1.5 | 1412 | R$ 8,900.60 | 37% | 1.16 | R$ 2,740.40 | 0.97 |
| adx_period=20, adx_min=35, atr_mult=3.0 | 441 | R$ 6,226.20 | 39% | 1.26 | R$ 1,234.20 | 0.95 |
| adx_period=10, adx_min=35, atr_mult=4.0 | 1783 | R$ 12,089.40 | 38% | 1.13 | R$ 3,521.80 | 0.95 |
| adx_period=28, adx_min=40, atr_mult=4.0 | 90 | R$ 2,943.80 | 47% | 1.61 | R$ 833.20 | 0.92 |
| adx_period=20, adx_min=35, atr_mult=4.0 | 438 | R$ 6,168.40 | 40% | 1.24 | R$ 1,466.40 | 0.91 |
