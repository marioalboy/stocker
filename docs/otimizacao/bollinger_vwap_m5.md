# Otimização walk-forward: `bollinger_vwap` em WIN$AUTO (M5)

- Dados: `dados\win_m5.csv`, 02/05/2023 a 30/11/2026 (99,998 barras)
- Custo: R$ 1.50 por contrato por lado; volume 1; stop de proteção 600 pontos; sessão 09:15–17:00, zeragem 17:45
- Grade: 432 combinações válidas de 432; escolha pelo maior Sharpe no treino de 12 meses (mínimo 30 operações), testada nos 3 meses seguintes

## Fora da amostra (01/06/2024 a 30/11/2026)

| | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| walk-forward | 842 | R$ -4,891.00 | 52% | 0.87 | R$ 5,981.40 | -1.02 |
| parâmetros padrão da estratégia | 2126 | R$ -8,782.80 | 55% | 0.90 | R$ 11,621.40 | -1.17 |

## Janelas

| teste | parâmetros escolhidos no treino | Sharpe treino | operações | resultado |
|---|---|---|---|---|
| 06/2024–08/2024 | period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=3.0, max_bars=48 | 1.54 | 46 | R$ 449.40 |
| 09/2024–11/2024 | period=10, width=2.5, use_vwap=False, exit_at=mid, stop_atr=1.5, max_bars=24 | 0.83 | 42 | R$ -378.40 |
| 12/2024–02/2025 | period=20, width=2.0, use_vwap=False, exit_at=mid, stop_atr=3.0, max_bars=24 | 1.36 | 204 | R$ -2,429.40 |
| 03/2025–05/2025 | period=20, width=3.0, use_vwap=True, exit_at=mid, stop_atr=2.0, max_bars=24 | 0.60 | 31 | R$ -163.40 |
| 06/2025–08/2025 | period=10, width=2.5, use_vwap=True, exit_at=vwap, stop_atr=3.0, max_bars=24 | 0.89 | 43 | R$ -1,091.40 |
| 09/2025–11/2025 | period=30, width=2.0, use_vwap=True, exit_at=vwap, stop_atr=3.0, max_bars=12 | 0.65 | 192 | R$ 653.80 |
| 12/2025–02/2026 | period=20, width=3.0, use_vwap=True, exit_at=vwap, stop_atr=1.5, max_bars=48 | 1.41 | 20 | R$ -3.00 |
| 03/2026–05/2026 | period=30, width=2.0, use_vwap=True, exit_at=vwap, stop_atr=1.5, max_bars=48 | 1.42 | 220 | R$ -1,361.00 |
| 06/2026–08/2026 | period=20, width=3.0, use_vwap=False, exit_at=vwap, stop_atr=1.5, max_bars=48 | 0.78 | 27 | R$ -377.60 |
| 09/2026–11/2026 | period=20, width=3.0, use_vwap=False, exit_at=vwap, stop_atr=1.5, max_bars=24 | 0.84 | 17 | R$ -190.00 |

## 10 melhores no histórico inteiro (dentro da amostra: otimista)

| parâmetros | operações | resultado | acerto | fator de lucro | drawdown máx. | Sharpe |
|---|---|---|---|---|---|---|
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=1.5, max_bars=24 | 669 | R$ 928.00 | 58% | 1.04 | R$ 2,524.20 | 0.22 |
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=1.5, max_bars=48 | 669 | R$ 928.00 | 58% | 1.04 | R$ 2,524.20 | 0.22 |
| period=10, width=2.0, use_vwap=True, exit_at=vwap, stop_atr=3.0, max_bars=12 | 3133 | R$ 1,789.80 | 56% | 1.02 | R$ 4,423.80 | 0.20 |
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=1.5, max_bars=12 | 670 | R$ 809.40 | 57% | 1.03 | R$ 2,586.60 | 0.19 |
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=2.0, max_bars=24 | 667 | R$ 672.00 | 59% | 1.03 | R$ 2,533.40 | 0.16 |
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=2.0, max_bars=48 | 667 | R$ 672.00 | 59% | 1.03 | R$ 2,533.40 | 0.16 |
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=3.0, max_bars=48 | 666 | R$ 646.80 | 60% | 1.03 | R$ 2,369.80 | 0.15 |
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=3.0, max_bars=24 | 666 | R$ 603.60 | 60% | 1.03 | R$ 2,369.80 | 0.14 |
| period=10, width=2.5, use_vwap=True, exit_at=mid, stop_atr=2.0, max_bars=12 | 668 | R$ 441.00 | 58% | 1.02 | R$ 2,625.00 | 0.10 |
| period=10, width=2.0, use_vwap=True, exit_at=mid, stop_atr=1.5, max_bars=12 | 3437 | R$ 767.80 | 60% | 1.01 | R$ 5,883.80 | 0.09 |
