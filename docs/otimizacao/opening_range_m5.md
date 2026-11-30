# Otimização walk-forward: `opening_range` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–17:00, zeragem 17:45
- Grade: 480 combinações válidas de 480; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 295 | R$ -2,610.60 | 34% | 0.88 | R$ 3,722.40 | -0.56 |
| parâmetros fixos do config | 301 | R$ 2,567.80 | 40% | 1.12 | R$ 1,949.80 | 0.58 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | range_minutes=30, entry_until=11:30, stop=opposite, target_mult=3.0, max_range=1500 | 2.02 | 62 | R$ -672.40 |
| 09/2024–11/2024 | range_minutes=30, entry_until=10:30, stop=opposite, target_mult=3.0, max_range=1000 | 1.72 | 36 | R$ 74.20 |
| 12/2024–02/2025 | range_minutes=30, entry_until=10:30, stop=opposite, target_mult=3.0, max_range=600 | 1.60 | 13 | R$ -717.40 |
| 03/2025–05/2025 | range_minutes=60, entry_until=11:30, stop=opposite, target_mult=3.0, max_range=1000 | 1.50 | 31 | R$ 487.80 |
| 06/2025–08/2025 | range_minutes=60, entry_until=10:30, stop=mid, target_mult=None, max_range=None | 1.76 | 29 | R$ 677.20 |
| 09/2025–11/2025 | range_minutes=60, entry_until=10:30, stop=opposite, target_mult=None, max_range=None | 2.29 | 33 | R$ 318.20 |
| 12/2025–02/2026 | range_minutes=60, entry_until=10:30, stop=opposite, target_mult=None, max_range=None | 2.51 | 37 | R$ -23.20 |
| 03/2026–05/2026 | range_minutes=30, entry_until=11:30, stop=opposite, target_mult=2.0, max_range=600 | 1.88 | 0 | R$ 0.00 |
| 06/2026–08/2026 | range_minutes=60, entry_until=10:30, stop=opposite, target_mult=2.0, max_range=1000 | 1.26 | 1 | R$ -123.00 |
| 09/2026–11/2026 | range_minutes=15, entry_until=10:30, stop=mid, target_mult=1.0, max_range=None | 1.14 | 53 | R$ -2,632.00 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| range_minutes=60, entry_until=10:30, stop=opposite, target_mult=None, max_range=1500 | 447 | R$ 9,088.80 | 40% | 1.29 | R$ 2,114.60 | 1.11 |
| range_minutes=60, entry_until=10:30, stop=opposite, target_mult=3.0, max_range=1500 | 447 | R$ 8,801.20 | 40% | 1.28 | R$ 2,114.60 | 1.11 |
| range_minutes=60, entry_until=10:30, stop=opposite, target_mult=2.0, max_range=1500 | 447 | R$ 8,254.40 | 41% | 1.27 | R$ 2,087.80 | 1.10 |
| range_minutes=60, entry_until=11:30, stop=opposite, target_mult=None, max_range=1500 | 638 | R$ 9,794.80 | 39% | 1.22 | R$ 2,498.40 | 1.04 |
| range_minutes=60, entry_until=11:30, stop=opposite, target_mult=3.0, max_range=1500 | 638 | R$ 9,409.20 | 40% | 1.21 | R$ 2,371.60 | 1.03 |
| range_minutes=60, entry_until=10:30, stop=opposite, target_mult=3.0, max_range=1000 | 293 | R$ 6,093.00 | 43% | 1.31 | R$ 1,260.00 | 1.02 |
| range_minutes=60, entry_until=10:30, stop=opposite, target_mult=None, max_range=1000 | 293 | R$ 6,322.20 | 42% | 1.32 | R$ 1,194.40 | 1.01 |
| range_minutes=60, entry_until=10:30, stop=mid, target_mult=None, max_range=1500 | 447 | R$ 8,130.20 | 37% | 1.27 | R$ 2,267.40 | 1.01 |
| range_minutes=60, entry_until=10:30, stop=mid, target_mult=3.0, max_range=1500 | 447 | R$ 7,765.40 | 38% | 1.26 | R$ 2,302.60 | 1.00 |
| range_minutes=60, entry_until=10:30, stop=opposite, target_mult=2.0, max_range=1000 | 293 | R$ 5,419.40 | 44% | 1.28 | R$ 1,330.60 | 0.97 |
