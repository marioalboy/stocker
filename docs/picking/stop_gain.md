# Alvo (stop gain) no stock picking (day trade)

74 ações, escolha 01/07/2022 a 31/12/2024 (623 pregões), fora da amostra 01/01/2025 a 30/11/2026 (473 pregões). Custo 0,05% ida e volta, sem IR. Conferência da regra de entrada com `rules.evaluate`: 300 de 300 barras iguais.

## Pontuação técnica >= 8 (de 9)

10038 sinais (primeiro de cada ação no dia).

### Por operação (sem limite de capital)

| saída | ops escolha | acerto escolha | ret médio escolha | R médio escolha | PF escolha | saiu no stop escolha | saiu no alvo escolha | ops fora | acerto fora | ret médio fora | R médio fora | PF fora | saiu no stop fora | saiu no alvo fora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem alvo (atual) | 5561 | 42% | -0,078% | -0,07 | 0,86 | 37% | 0% | 4475 | 46% | -0,006% | +0,01 | 0,99 | 32% | 0% |
| alvo +0,5% | 5561 | 65% | -0,063% | -0,06 | 0,82 | 26% | 64% | 4475 | 67% | -0,032% | -0,02 | 0,90 | 24% | 66% |
| alvo +1% | 5561 | 51% | -0,060% | -0,05 | 0,88 | 34% | 41% | 4475 | 53% | -0,003% | +0,01 | 0,99 | 30% | 43% |
| alvo +1,5% | 5561 | 46% | -0,065% | -0,05 | 0,88 | 36% | 25% | 4475 | 48% | +0,002% | +0,02 | 1,01 | 31% | 25% |
| alvo +2% | 5561 | 44% | -0,069% | -0,06 | 0,87 | 37% | 15% | 4475 | 47% | +0,009% | +0,02 | 1,02 | 32% | 15% |
| alvo +3% | 5561 | 43% | -0,080% | -0,07 | 0,86 | 37% | 6% | 4475 | 46% | +0,003% | +0,02 | 1,01 | 32% | 5% |
| alvo 1R | 5561 | 48% | -0,058% | -0,05 | 0,89 | 34% | 34% | 4475 | 51% | -0,002% | +0,01 | 1,00 | 30% | 36% |
| alvo 1,5R | 5561 | 44% | -0,057% | -0,05 | 0,89 | 36% | 19% | 4475 | 47% | +0,001% | +0,01 | 1,00 | 31% | 20% |
| alvo 2R | 5561 | 43% | -0,067% | -0,06 | 0,88 | 37% | 10% | 4475 | 47% | +0,006% | +0,02 | 1,01 | 32% | 11% |
| alvo 3R | 5561 | 43% | -0,072% | -0,07 | 0,87 | 37% | 3% | 4475 | 46% | -0,002% | +0,02 | 1,00 | 32% | 4% |

### Carteira do robô (R$ 10 mil)

| saída | ops escolha | acerto escolha | total escolha | R$/ano escolha | pior queda escolha | ops fora | acerto fora | total fora | R$/ano fora | pior queda fora |
|---|---|---|---|---|---|---|---|---|---|---|
| sem alvo (atual) | 2050 | 42% | R$ -7.411 | R$ -2.974 | R$ -8.280 | 1392 | 45% | R$ -2.371 | R$ -1.253 | R$ -3.418 |
| alvo +0,5% | 3479 | 67% | R$ -8.280 | R$ -3.323 | R$ -8.367 | 2479 | 68% | R$ -3.050 | R$ -1.612 | R$ -3.834 |
| alvo +1% | 2709 | 52% | R$ -5.650 | R$ -2.267 | R$ -6.290 | 1862 | 54% | R$ -1.052 | R$ -556 | R$ -3.877 |
| alvo +1,5% | 2345 | 46% | R$ -5.608 | R$ -2.250 | R$ -6.577 | 1614 | 49% | R$ -936 | R$ -495 | R$ -3.827 |
| alvo +2% | 2203 | 44% | R$ -6.475 | R$ -2.598 | R$ -7.487 | 1507 | 47% | R$ -850 | R$ -449 | R$ -3.236 |
| alvo +3% | 2101 | 42% | R$ -7.784 | R$ -3.123 | R$ -8.308 | 1428 | 46% | R$ -900 | R$ -475 | R$ -2.603 |
| alvo 1R | 2464 | 48% | R$ -5.171 | R$ -2.075 | R$ -5.750 | 1697 | 51% | R$ -1.132 | R$ -598 | R$ -3.503 |
| alvo 1,5R | 2232 | 44% | R$ -5.290 | R$ -2.123 | R$ -5.816 | 1523 | 47% | R$ -989 | R$ -523 | R$ -3.055 |
| alvo 2R | 2120 | 42% | R$ -6.131 | R$ -2.460 | R$ -7.029 | 1457 | 46% | R$ -809 | R$ -428 | R$ -3.084 |
| alvo 3R | 2058 | 42% | R$ -6.553 | R$ -2.630 | R$ -7.688 | 1409 | 45% | R$ -1.399 | R$ -739 | R$ -3.168 |

Melhor no período de escolha (carteira): **alvo 1R** (R$ -5.171); fora da amostra: R$ -1.132.

## Pontuação técnica >= 9 (de 9)

2058 sinais (primeiro de cada ação no dia).

### Por operação (sem limite de capital)

| saída | ops escolha | acerto escolha | ret médio escolha | R médio escolha | PF escolha | saiu no stop escolha | saiu no alvo escolha | ops fora | acerto fora | ret médio fora | R médio fora | PF fora | saiu no stop fora | saiu no alvo fora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem alvo (atual) | 1116 | 44% | -0,093% | -0,07 | 0,84 | 30% | 0% | 942 | 45% | -0,045% | -0,02 | 0,92 | 29% | 0% |
| alvo +0,5% | 1116 | 67% | -0,090% | -0,06 | 0,77 | 22% | 65% | 942 | 69% | -0,036% | -0,02 | 0,89 | 21% | 68% |
| alvo +1% | 1116 | 53% | -0,072% | -0,04 | 0,86 | 28% | 44% | 942 | 54% | -0,014% | +0,00 | 0,97 | 26% | 45% |
| alvo +1,5% | 1116 | 46% | -0,097% | -0,06 | 0,83 | 30% | 25% | 942 | 48% | -0,017% | +0,00 | 0,97 | 28% | 28% |
| alvo +2% | 1116 | 45% | -0,075% | -0,05 | 0,87 | 30% | 16% | 942 | 46% | -0,012% | +0,01 | 0,98 | 29% | 17% |
| alvo +3% | 1116 | 44% | -0,082% | -0,05 | 0,86 | 30% | 6% | 942 | 45% | -0,032% | -0,01 | 0,94 | 29% | 5% |
| alvo 1R | 1116 | 48% | -0,068% | -0,04 | 0,88 | 29% | 30% | 942 | 50% | -0,016% | -0,00 | 0,97 | 27% | 31% |
| alvo 1,5R | 1116 | 45% | -0,069% | -0,05 | 0,88 | 30% | 14% | 942 | 46% | -0,023% | -0,00 | 0,96 | 29% | 16% |
| alvo 2R | 1116 | 45% | -0,071% | -0,05 | 0,88 | 30% | 7% | 942 | 46% | -0,027% | -0,00 | 0,95 | 29% | 8% |
| alvo 3R | 1116 | 44% | -0,084% | -0,06 | 0,86 | 30% | 2% | 942 | 45% | -0,033% | -0,00 | 0,94 | 29% | 2% |

### Carteira do robô (R$ 10 mil)

| saída | ops escolha | acerto escolha | total escolha | R$/ano escolha | pior queda escolha | ops fora | acerto fora | total fora | R$/ano fora | pior queda fora |
|---|---|---|---|---|---|---|---|---|---|---|
| sem alvo (atual) | 859 | 44% | R$ -2.047 | R$ -821 | R$ -2.723 | 647 | 44% | R$ -2.368 | R$ -1.251 | R$ -3.813 |
| alvo +0,5% | 1028 | 67% | R$ -3.794 | R$ -1.523 | R$ -3.923 | 805 | 69% | R$ -1.491 | R$ -788 | R$ -2.703 |
| alvo +1% | 961 | 54% | R$ -2.427 | R$ -974 | R$ -2.710 | 744 | 54% | R$ -256 | R$ -136 | R$ -2.544 |
| alvo +1,5% | 897 | 46% | R$ -3.329 | R$ -1.336 | R$ -3.654 | 698 | 48% | R$ -1.096 | R$ -579 | R$ -3.169 |
| alvo +2% | 879 | 45% | R$ -2.033 | R$ -816 | R$ -2.371 | 676 | 46% | R$ -776 | R$ -410 | R$ -3.175 |
| alvo +3% | 863 | 45% | R$ -2.493 | R$ -1.000 | R$ -2.809 | 654 | 44% | R$ -1.640 | R$ -867 | R$ -3.199 |
| alvo 1R | 923 | 48% | R$ -1.391 | R$ -558 | R$ -2.006 | 704 | 50% | R$ -677 | R$ -358 | R$ -2.963 |
| alvo 1,5R | 884 | 46% | R$ -1.705 | R$ -684 | R$ -2.277 | 674 | 45% | R$ -1.390 | R$ -735 | R$ -3.173 |
| alvo 2R | 869 | 45% | R$ -1.591 | R$ -639 | R$ -2.196 | 656 | 45% | R$ -1.400 | R$ -740 | R$ -3.276 |
| alvo 3R | 859 | 44% | R$ -1.740 | R$ -698 | R$ -2.640 | 649 | 44% | R$ -1.921 | R$ -1.015 | R$ -3.514 |

Melhor no período de escolha (carteira): **alvo 1R** (R$ -1.391); fora da amostra: R$ -677.

## Pontuação técnica >= 7 (de 9)

12518 sinais (primeiro de cada ação no dia).

### Por operação (sem limite de capital)

| saída | ops escolha | acerto escolha | ret médio escolha | R médio escolha | PF escolha | saiu no stop escolha | saiu no alvo escolha | ops fora | acerto fora | ret médio fora | R médio fora | PF fora | saiu no stop fora | saiu no alvo fora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem alvo (atual) | 6864 | 43% | -0,068% | -0,07 | 0,88 | 38% | 0% | 5652 | 46% | -0,002% | +0,01 | 1,00 | 33% | 0% |
| alvo +0,5% | 6864 | 65% | -0,067% | -0,06 | 0,81 | 27% | 64% | 5652 | 67% | -0,032% | -0,02 | 0,90 | 24% | 66% |
| alvo +1% | 6864 | 51% | -0,057% | -0,05 | 0,88 | 34% | 41% | 5652 | 53% | -0,004% | +0,01 | 0,99 | 30% | 43% |
| alvo +1,5% | 6864 | 46% | -0,060% | -0,06 | 0,89 | 36% | 25% | 5652 | 48% | +0,002% | +0,02 | 1,00 | 32% | 26% |
| alvo +2% | 6864 | 44% | -0,061% | -0,06 | 0,89 | 37% | 15% | 5652 | 47% | +0,011% | +0,03 | 1,02 | 32% | 16% |
| alvo +3% | 6864 | 43% | -0,072% | -0,07 | 0,87 | 37% | 6% | 5652 | 46% | +0,005% | +0,02 | 1,01 | 33% | 5% |
| alvo 1R | 6864 | 49% | -0,048% | -0,05 | 0,91 | 34% | 35% | 5652 | 52% | +0,002% | +0,01 | 1,00 | 30% | 36% |
| alvo 1,5R | 6864 | 45% | -0,052% | -0,06 | 0,90 | 37% | 19% | 5652 | 48% | +0,008% | +0,01 | 1,02 | 32% | 20% |
| alvo 2R | 6864 | 43% | -0,059% | -0,06 | 0,89 | 37% | 10% | 5652 | 47% | +0,012% | +0,02 | 1,02 | 32% | 12% |
| alvo 3R | 6864 | 43% | -0,063% | -0,06 | 0,89 | 37% | 3% | 5652 | 46% | +0,001% | +0,02 | 1,00 | 33% | 4% |

### Carteira do robô (R$ 10 mil)

| saída | ops escolha | acerto escolha | total escolha | R$/ano escolha | pior queda escolha | ops fora | acerto fora | total fora | R$/ano fora | pior queda fora |
|---|---|---|---|---|---|---|---|---|---|---|
| sem alvo (atual) | 2180 | 42% | R$ -6.403 | R$ -2.569 | R$ -7.429 | 1517 | 44% | R$ -2.043 | R$ -1.080 | R$ -4.080 |
| alvo +0,5% | 3948 | 67% | R$ -8.265 | R$ -3.316 | R$ -8.384 | 2753 | 68% | R$ -4.779 | R$ -2.526 | R$ -5.556 |
| alvo +1% | 2995 | 53% | R$ -4.966 | R$ -1.993 | R$ -5.806 | 2038 | 54% | R$ -1.053 | R$ -557 | R$ -4.010 |
| alvo +1,5% | 2546 | 46% | R$ -5.130 | R$ -2.059 | R$ -6.038 | 1773 | 48% | R$ -613 | R$ -324 | R$ -3.653 |
| alvo +2% | 2371 | 44% | R$ -5.744 | R$ -2.305 | R$ -6.879 | 1655 | 46% | R$ -769 | R$ -406 | R$ -3.988 |
| alvo +3% | 2245 | 42% | R$ -6.675 | R$ -2.679 | R$ -7.530 | 1560 | 45% | R$ -746 | R$ -394 | R$ -3.670 |
| alvo 1R | 2691 | 48% | R$ -4.785 | R$ -1.920 | R$ -5.427 | 1867 | 50% | R$ -1.002 | R$ -530 | R$ -3.819 |
| alvo 1,5R | 2397 | 45% | R$ -4.076 | R$ -1.636 | R$ -5.066 | 1666 | 47% | R$ -480 | R$ -254 | R$ -3.337 |
| alvo 2R | 2269 | 43% | R$ -5.645 | R$ -2.265 | R$ -6.684 | 1593 | 45% | R$ -446 | R$ -236 | R$ -3.697 |
| alvo 3R | 2193 | 42% | R$ -5.398 | R$ -2.166 | R$ -6.664 | 1536 | 45% | R$ -1.078 | R$ -570 | R$ -3.717 |

Melhor no período de escolha (carteira): **alvo 1,5R** (R$ -4.076); fora da amostra: R$ -480.

## Método

Estudo das saídas do stock picking (day trade): stop móvel e alvo (stop gain), nas
barras M5 do histórico do MT5.

Entrada: a regra do robô ao vivo (src/stocker/picking/rules.py, versão 2), avaliada a cada
barra M5 fechada das 10:25 às 11:55 (o robô varre das 10:30 às 12:00), SEM o ponto de
notícia, que não existe no histórico: pontuação técnica máxima 9. Compra na abertura da
barra seguinte ao sinal (o robô compra a mercado no fechamento dela); stop inicial na
mínima da faixa de abertura (10:00-10:15), no máximo 3% abaixo do preço; zera às 16:30.

Saídas comparadas (todas zeram às 16:30 se o stop não for atingido):
- fixo: o stop inicial o dia todo, sem alvo (o robô hoje);
--saidas movel:
- empate +X%: quando a máxima atinge entrada x (1 + X), o stop sobe para a entrada;
- empate 1R: idem quando o ganho chega ao risco inicial (R = entrada - stop inicial);
- móvel X%: stop = maior máxima desde a entrada x (1 - X), nunca desce;
- móvel kR: stop = maior máxima desde a entrada - k x R, nunca desce;
- mínima N barras: stop = menor mínima das últimas N barras fechadas, nunca desce.
--saidas alvo (stop fixo mais uma ordem limitada de venda no alvo, desde a entrada):
- alvo +X%: vende em entrada x (1 + X);
- alvo kR: vende em entrada + k x R.
Alvo atingido quando a máxima chega nele; abertura acima do alvo vende na abertura. Se
stop e alvo cabem na mesma barra, conta o stop (conservador).
O stop novo é calculado no fechamento de cada barra e vale a partir da barra seguinte (o
robô alteraria o S/L da posição depois de cada barra fechada). Stop atingido: sai no
stop, ou na abertura se a barra abrir abaixo dele (salto). Preços do stop arredondados
para baixo no centavo.

Dois resultados:
1. Por operação, sem limite de capital: o primeiro sinal de cada ação no dia.
2. Carteira como a do robô: R$ 10 mil, até R$ 5 mil por ação em lotes de 100 (1 lote se
   a ação for cara e couber), risco até o stop <= R$ 200, sinais da mesma barra pela
   maior pontuação (empate: força relativa); a ação sem capital segue concorrendo nas
   barras seguintes até 12:00; o capital de uma posição encerrada volta a ficar livre.
   Sem a parada de R$ 300 no dia.
Custo 0,05% ida e volta, sem IR. Escolha da regra só no período de escolha; o período
fora da amostra serve para conferir.

Vieses: o universo é a carteira ATUAL do Ibovespa (sobrevivência) e as barras não são
ajustadas por proventos. Serve para comparar as saídas entre si, não como promessa de
resultado.

Uso:
    python scripts/estudo_picking_saidas.py --saidas movel [--min-score 8] [--out docs/picking/stop_movel.md]
    python scripts/estudo_picking_saidas.py --saidas alvo [--min-score 8] [--out docs/picking/stop_gain.md]
