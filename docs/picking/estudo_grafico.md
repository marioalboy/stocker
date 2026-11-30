# Estudo do score de gráfico (sem notícias)

74 ações (carteira atual do Ibovespa), 01/07/2022 a 30/11/2026 (exclusivo), 1101 pregões. Resultado da carteira de R$ 10 mil por ano (custo 0,05% ida e volta, sem IR). 2022 é parcial.

| variante | sinais | sinais/dia | ret_medio | acerto | payoff | operadas | 2022 | 2023 | 2024 | 2025 | 2026 | R$/ano | max_dd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rompimento (regra atual, sem notícia) | 34963 | 31.8 | -0.05% | 43% | 1.22 | 4443 | R$ -1.944 | R$ -3.708 | R$ -340 | R$ +1.544 | R$ -1.175 | R$ -1.275 | R$ 8.087 |
| + confirma | 29556 | 26.8 | -0.04% | 44% | 1.15 | 4051 | R$ +424 | R$ -186 | R$ -1.078 | R$ +805 | R$ -1.714 | R$ -397 | R$ 5.904 |
| + vwap | 34962 | 31.8 | -0.05% | 43% | 1.22 | 4442 | R$ -1.944 | R$ -3.708 | R$ -340 | R$ +1.551 | R$ -1.175 | R$ -1.274 | R$ 8.087 |
| + volume | 4193 | 3.8 | -0.04% | 44% | 1.18 | 2317 | R$ +200 | R$ +380 | R$ -198 | R$ +1.767 | R$ -3.226 | R$ -245 | R$ 4.147 |
| + tendencia | 11758 | 10.7 | -0.07% | 44% | 1.13 | 3305 | R$ -4.480 | R$ -3.109 | R$ -2.109 | R$ -927 | R$ -1.869 | R$ -2.836 | R$ 13.236 |
| + nao_esticada | 30342 | 27.6 | -0.05% | 43% | 1.23 | 4325 | R$ -1.596 | R$ -2.351 | R$ -124 | R$ +1.669 | R$ -1.538 | R$ -894 | R$ 6.067 |
| + gap | 33450 | 30.4 | -0.05% | 43% | 1.22 | 4384 | R$ -1.803 | R$ -3.704 | R$ -860 | R$ +1.668 | R$ -1.772 | R$ -1.468 | R$ 8.573 |
| tendencia + volume | 1356 | 1.2 | -0.03% | 46% | 1.13 | 1048 | R$ +687 | R$ -911 | R$ +644 | R$ +610 | R$ -1.024 | R$ +1 | R$ 1.686 |
| tendencia + volume + vwap + confirma | 1102 | 1.0 | -0.01% | 47% | 1.09 | 890 | R$ +362 | R$ -209 | R$ -278 | R$ +716 | R$ -1.180 | R$ -135 | R$ 1.661 |
| todos os filtros | 670 | 0.6 | +0.02% | 49% | 1.08 | 597 | R$ -379 | R$ -670 | R$ +944 | R$ +521 | R$ +281 | R$ +163 | R$ 1.395 |
| todos, carrega (1,5 ATR, 10 dias) | 670 | 0.6 | +0.28% | 21% | 4.87 | 395 | R$ +1.293 | R$ +1.398 | R$ +716 | R$ +1.099 | R$ +2.689 | R$ +1.682 | R$ 1.211 |
| tendencia + volume, carrega | 1356 | 1.2 | -0.02% | 19% | 4.31 | 595 | R$ +1.917 | R$ +2.358 | R$ +2.147 | R$ -579 | R$ +2.803 | R$ +1.984 | R$ 1.210 |
| rompimento, carrega | 34963 | 31.8 | +0.07% | 16% | 5.52 | 1836 | R$ -591 | R$ -724 | R$ -1.704 | R$ +2.308 | R$ +628 | R$ -19 | R$ 6.492 |
| tendencia + volume, carrega 2,5 ATR 20 dias | 1356 | 1.2 | +0.01% | 15% | 5.77 | 430 | R$ +602 | R$ +4.619 | R$ +1.941 | R$ +1.989 | R$ +1.428 | R$ +2.427 | R$ 1.281 |

Estudo do score de gráfico do stock picking, sem notícias, no histórico do MT5.

Entrada: primeira barra M5 do dia (até 12:00) em que todos os critérios do gráfico
valem; compra na abertura da barra seguinte; stop na mínima da faixa de abertura (15
primeiros minutos); não entra se o stop passar de 3% do preço.
Saída: zeragem às 16:30, ou (variantes "carrega") segue nos dias seguintes se fechou o
dia no lucro, com stop móvel em (maior fechamento - k x ATR diário) e prazo máximo.
Carteira: R$ 10 mil, até R$ 5 mil por posição em lotes de 100 (1 lote se a ação for
cara e couber), sinais tratados por ordem de chegada; custo 0,05% ida e volta.

Viés: o universo é a carteira ATUAL do Ibovespa (sobrevivência) e as barras não são
ajustadas por proventos. Serve para comparar regras entre si.
