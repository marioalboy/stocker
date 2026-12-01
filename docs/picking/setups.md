# Score por setups de gráfico diário (só compra)

Escolha: 01/06/2022 a 31/12/2024. Fora da amostra: 01/01/2025 a 29/11/2026. 74 ações. Sinais confirmados: 3502 na escolha, 2834 Fora da amostra. Resultados em R (múltiplos do risco) e em R$ por ano na carteira de R$ 10 mil com 1% de risco por operação.

## 1. Setups sozinhos (R médio por sinal, sem limite de capital)

| setup | sinais escolha | escolha alvo 2R | escolha alvo 3R | escolha stop móvel | FA alvo 2R | FA alvo 3R | FA stop móvel |
|---|---|---|---|---|---|---|---|
| pullback | 1797 | -0.126 | -0.102 | -0.080 | +0.088 | +0.152 | +0.263 |
| consolidacao | 52 | +0.043 | +0.055 | +0.000 | +0.447 | +0.621 | +0.251 |
| reteste | 1712 | +0.040 | +0.064 | +0.050 | +0.123 | +0.151 | +0.175 |

## 2. Pesos do score (regressão no período de escolha, saída: stop móvel)

| componente | sinais com | R médio com | R médio sem | coeficiente | pontos |
|---|---|---|---|---|---|
| s_pullback | 51% | -0.080 | +0.057 | +0.000 | **0** |
| s_consolidacao | 1% | +0.000 | -0.014 | -0.046 | **0** |
| s_reteste | 49% | +0.050 | -0.074 | +0.045 | **1** |
| c_mercado_alta | 69% | -0.025 | +0.013 | +0.020 | **0** |
| c_forca_relativa | 76% | +0.016 | -0.106 | +0.218 | **3** |
| c_tendencia_forte | 51% | -0.093 | +0.070 | -0.214 | **0** |
| c_volume | 20% | +0.016 | -0.021 | +0.020 | **0** |
| c_espaco_2R | 42% | +0.027 | -0.042 | +0.062 | **1** |
| c_nao_esticada | 81% | -0.053 | +0.154 | -0.159 | **0** |

## 3. Gatilho (score mínimo)

| score mínimo | escolha R$/ano | escolha operações | FA R$/ano | FA por ano | FA sem 26/10 | FA operações | FA acerto | FA R médio | FA pior queda |
|---|---|---|---|---|---|---|---|---|---|
| 0 | R$ -1.024 | 372 | **R$ +1.546** | 2025: R$ +1.938, 2026: R$ +1.017 | R$ +2.072 | 249 | 37% | +0.15 | R$ 1.647 |
| 1 | R$ -875 | 369 | **R$ +955** | 2025: R$ +1.217, 2026: R$ +608 | R$ +1.611 | 248 | 35% | +0.12 | R$ 1.832 |
| 2 | R$ -1.027 | 372 | **R$ +657** | 2025: R$ +1.200, 2026: R$ +55 | R$ +1.280 | 230 | 36% | +0.10 | R$ 1.926 |
| 3 | R$ -1.307 | 355 | **R$ +546** | 2025: R$ +509, 2026: R$ +535 | R$ +1.274 | 221 | 36% | +0.12 | R$ 2.450 |
| 4 | R$ -1.584 | 314 | **R$ +1.208** | 2025: R$ +1.379, 2026: R$ +930 | R$ +2.607 | 183 | 39% | +0.25 | R$ 2.796 |
| 5 | R$ +220 | 155 | **R$ +2.547** | 2025: R$ +2.140, 2026: R$ +2.729 | R$ +2.834 | 113 | 43% | +0.48 | R$ 1.322 |

## 4. Regra escolhida: score >= 5, saída stop móvel, risco 1%

| | escolha | Fora da amostra |
|---|---|---|
| R$ por ano | R$ +220 | **R$ +2.547** |
| por ano | 2022: R$ -840, 2023: R$ +1.886, 2024: R$ -477 | 2025: R$ +2.140, 2026: R$ +2.729 |
| sem o choque de 26/10/2026 | — | R$ +2.834 |
| operações | 155 | 113 |
| acerto | 39% | 43% |
| R médio por operação | +0.09 | +0.48 |
| pior queda | R$ 1.677 | R$ 1.322 |
| comprar e segurar as 74 ações (R$/ano) | R$ +840 | R$ +2.431 |
| com risco de 2% por operação (FA) | — | R$ +3.316 (pior queda R$ 1.169) |

Estudo do score por setups de gráfico diário (só compra), com gestão de risco por R.

Setups (sinal no fechamento do dia t, com dados até t):
  pullback     tendência de alta clara e recuo até a MM20 (mínima tocou a MM20), depois de
               recuar pelo menos 1 ATR da máxima de 10 dias. Stop: mínima de 3 dias - 0,1 ATR.
  consolidacao 15 pregões lateralizados (amplitude <= 3,5 ATR) e fechamento acima da máxima
               da faixa com volume >= 1,5x a média. Stop: mínima da faixa - 0,1 ATR.
  reteste      rompeu a máxima de 20 dias há 2 a 10 pregões e voltou ao patamar rompido
               (mínima até 0,3 ATR acima dele) fechando acima. Stop: min(mínima, patamar) - 0,5 ATR.

Gatilho: ordem de compra acima da máxima do dia do sinal, válida só no dia seguinte
(entra em max(abertura, máxima do sinal)); sem confirmação, não compra.
Saídas testadas: alvo 2R, alvo 3R e stop móvel (maior fechamento - 2,5 ATR), todas com
stop inicial e prazo de 20 pregões. Em barras diárias, se stop e alvo cabem no mesmo
dia, conta o stop (conservador); abertura além do stop/alvo sai na abertura.
Risco: 1% do capital por operação (R$ 100 em R$ 10 mil), lotes de 100; se 1 lote passar de
1%, aceita até 2%; acima disso não opera. Exposição total <= capital (sem alavancagem).
Custo 0,05% ida e volta, sem IR.

Pesos do score: regressão linear do resultado em R sobre os componentes (setups e
contexto), SÓ no período de escolha; coeficientes positivos viram pontos inteiros.
O gatilho (score mínimo) também é escolhido só no período de escolha. Depois tudo é
conferido Fora da amostra.

Viés: universo = carteira ATUAL do Ibovespa; preços sem ajuste por proventos.
