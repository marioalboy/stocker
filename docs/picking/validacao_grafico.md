# Validação Fora da amostra do score de gráfico

Escolha: 01/07/2022 a 31/12/2024. Fora da amostra: 01/01/2025 a 29/11/2026. Carteira de R$ 10 mil zerada em cada período, valores em R$ por ano, custo 0,05% ida e volta, sem IR. "Sem limite" = R$ 5 mil em cada sinal, sem limite de capital (mostra se a regra ganha sem depender de quais sinais couberam).

| # | variante | escolha R$/ano | escolha sem limite | FA R$/ano | FA por ano | FA sem limite | FA ret. médio sinal | FA acerto | FA pior queda |
|---|---|---|---|---|---|---|---|---|---|
| 1 | tend+vol | carrega 2.5 ATR 20d | R$ +2.859 | R$ -1.057 | **R$ +1.788** | 2025: R$ +1.989. 2026: R$ +1.428 | R$ +1.569 | +0.10% | 16% | R$ 1.281 |
| 2 | tend+vol | carrega 1.5 ATR 10d | R$ +2.563 | R$ -2.230 | **R$ +1.164** | 2025: R$ -579. 2026: R$ +2.803 | R$ +2.188 | +0.14% | 19% | R$ 1.210 |
| 3 | tend+vol | carrega 2 ATR 15d | R$ +1.761 | R$ -2.504 | **R$ +1.481** | 2025: R$ +1.009. 2026: R$ +1.821 | R$ +3.068 | +0.19% | 18% | R$ 1.116 |
| 4 | tend+vol | carrega 3 ATR 30d | R$ +1.636 | R$ -797 | **R$ +1.127** | 2025: R$ +2.534. 2026: R$ -380 | R$ +1.583 | +0.10% | 14% | R$ 1.421 |
| 5 | tend+vol+nao_esticada | carrega 1.5 ATR 10d | R$ +1.527 | R$ -1.884 | **R$ +1.419** | 2025: R$ +57. 2026: R$ +2.655 | R$ +4.935 | +0.50% | 20% | R$ 1.249 |
| 6 | todos sem vwap | carrega 1.5 ATR 10d | R$ +1.360 | R$ +228 | **R$ +1.982** | 2025: R$ +1.099. 2026: R$ +2.689 | R$ +4.551 | +0.64% | 22% | R$ 1.211 |
| 7 | tend+vol+nao_esticada | carrega 2.5 ATR 20d | R$ +1.287 | R$ -1.046 | **R$ +2.253** | 2025: R$ +2.250. 2026: R$ +2.056 | R$ +5.296 | +0.53% | 18% | R$ 874 |
| 8 | tend+vol+nao_esticada | carrega 3 ATR 30d | R$ +1.135 | R$ -1.535 | **R$ +1.549** | 2025: R$ +2.510. 2026: R$ +451 | R$ +4.917 | +0.50% | 16% | R$ 1.045 |
| 9 | todos sem vwap | carrega 2.5 ATR 20d | R$ +292 | R$ -150 | **R$ +1.598** | 2025: R$ +1.806. 2026: R$ +1.248 | R$ +4.619 | +0.65% | 20% | R$ 1.299 |
| 10 | tend+vol+nao_esticada | carrega 2 ATR 15d | R$ +183 | R$ -2.741 | **R$ +1.791** | 2025: R$ +1.138. 2026: R$ +2.285 | R$ +5.934 | +0.60% | 20% | R$ 1.154 |
| 11 | tend+vol | zera no dia | R$ +168 | R$ -571 | **R$ -217** | 2025: R$ +610. 2026: R$ -1.024 | R$ -455 | -0.03% | 46% | R$ 1.431 |
| 12 | todos sem vwap | carrega 3 ATR 30d | R$ +73 | R$ -294 | **R$ +1.855** | 2025: R$ +3.536. 2026: R$ +10 | R$ +4.581 | +0.64% | 18% | R$ 1.308 |
| 13 | todos sem vwap | carrega 2 ATR 15d | R$ +66 | R$ -682 | **R$ +2.095** | 2025: R$ +2.214. 2026: R$ +1.790 | R$ +5.075 | +0.71% | 21% | R$ 1.197 |
| 14 | todos sem vwap | zera no dia | R$ -42 | R$ -248 | **R$ +420** | 2025: R$ +521. 2026: R$ +281 | R$ +669 | +0.09% | 51% | R$ 1.147 |
| 15 | tend+vol+nao_esticada | zera no dia | R$ -68 | R$ -381 | **R$ +209** | 2025: R$ +412. 2026: R$ -12 | R$ +356 | +0.04% | 48% | R$ 1.070 |
| 16 | rompimento | carrega 2 ATR 15d | R$ -400 | R$ -7.337 | **R$ +1.586** | 2025: R$ +1.853. 2026: R$ +1.179 | R$ +171.814 | +0.43% | 14% | R$ 2.897 |
| 17 | rompimento | carrega 2.5 ATR 20d | R$ -761 | R$ +11.745 | **R$ +1.293** | 2025: R$ +3.812. 2026: R$ -1.341 | R$ +193.695 | +0.49% | 13% | R$ 3.253 |
| 18 | rompimento | carrega 3 ATR 30d | R$ -1.059 | R$ +30.806 | **R$ +2.237** | 2025: R$ +3.384. 2026: R$ +891 | R$ +262.934 | +0.66% | 10% | R$ 2.796 |
| 19 | rompimento | carrega 1.5 ATR 10d | R$ -1.205 | R$ -34.495 | **R$ +1.094** | 2025: R$ +1.463. 2026: R$ +628 | R$ +105.165 | +0.26% | 15% | R$ 2.856 |
| 20 | rompimento | zera no dia | R$ -2.391 | R$ -26.907 | **R$ +193** | 2025: R$ +1.544. 2026: R$ -1.175 | R$ -12.906 | -0.03% | 42% | R$ 2.947 |

## Efeito de seleção

Ordem dos sinais da mesma barra sorteada 200 vezes (resultado total do período, R$).

| variante | período | regra atual | p5 | mediana | p95 | % sorteios no lucro |
|---|---|---|---|---|---|---|
| tend+vol | carrega 2,5 ATR 20d | escolha | R$ +7.162 | R$ +6.605 | R$ +7.013 | R$ +7.389 | 100% |
| tend+vol | carrega 2,5 ATR 20d | Fora da amostra | R$ +3.417 | R$ +3.202 | R$ +3.627 | R$ +3.946 | 100% |
| tend+vol | carrega 1,5 ATR 10d | escolha | R$ +6.422 | R$ +5.608 | R$ +6.026 | R$ +6.462 | 100% |
| tend+vol | carrega 1,5 ATR 10d | Fora da amostra | R$ +2.224 | R$ +2.133 | R$ +2.538 | R$ +2.984 | 100% |
| tend+vol | carrega 2 ATR 15d | escolha | R$ +4.412 | R$ +3.589 | R$ +4.104 | R$ +4.663 | 100% |
| tend+vol | carrega 2 ATR 15d | Fora da amostra | R$ +2.830 | R$ +2.711 | R$ +2.951 | R$ +3.186 | 100% |

Variante escolhida pelo período de escolha: **tend+vol | carrega 2,5 ATR 20d**.

Validação Fora da amostra do score de gráfico do stock picking.

1. Grade de variantes (filtros x forma de sair), simulada no histórico inteiro.
2. Escolha da melhor SÓ pelo período de escolha (padrão: 01/07/2022 a 31/12/2024).
3. Resultado de todas no período Fora da amostra (01/01/2025 até ontem), cada período
   com a carteira começando zerada em R$ 10 mil.
4. Teste do efeito de seleção: a carteira só cabe parte dos sinais (ordem de chegada).
   Refaz a carteira N vezes sorteando a ordem dos sinais da mesma barra, e calcula o
   resultado "sem limite de capital" (R$ 5 mil em cada sinal) para ver se o ganho vem
   da regra ou de quais sinais couberam.
