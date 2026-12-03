# Stop móvel no stock picking (day trade)

74 ações, escolha 01/07/2022 a 31/12/2024 (623 pregões), fora da amostra 01/01/2025 a 30/11/2026 (473 pregões). Custo 0,05% ida e volta, sem IR. Conferência da regra de entrada com `rules.evaluate`: 300 de 300 barras iguais.

## Pontuação técnica >= 8 (de 9)

10038 sinais (primeiro de cada ação no dia).

### Por operação (sem limite de capital)

| saída | ops escolha | acerto escolha | ret médio escolha | R médio escolha | PF escolha | saiu no stop escolha | ops fora | acerto fora | ret médio fora | R médio fora | PF fora | saiu no stop fora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixo (atual) | 5561 | 42% | -0,078% | -0,07 | 0,86 | 37% | 4475 | 46% | -0,006% | +0,01 | 0,99 | 32% |
| empate +0,5% | 5561 | 21% | -0,104% | -0,09 | 0,72 | 70% | 4475 | 26% | -0,034% | -0,01 | 0,90 | 65% |
| empate +1% | 5561 | 34% | -0,100% | -0,08 | 0,80 | 51% | 4475 | 38% | -0,026% | -0,00 | 0,94 | 45% |
| empate +1,5% | 5561 | 39% | -0,096% | -0,08 | 0,82 | 42% | 4475 | 43% | -0,016% | +0,01 | 0,97 | 37% |
| empate 1R | 5561 | 36% | -0,093% | -0,08 | 0,82 | 46% | 4475 | 40% | -0,018% | +0,00 | 0,96 | 40% |
| móvel 0,5% | 5561 | 31% | -0,091% | -0,08 | 0,65 | 99% | 4475 | 35% | -0,047% | -0,03 | 0,80 | 99% |
| móvel 1% | 5561 | 36% | -0,107% | -0,09 | 0,74 | 82% | 4475 | 39% | -0,034% | -0,01 | 0,91 | 78% |
| móvel 1,5% | 5561 | 39% | -0,103% | -0,09 | 0,79 | 61% | 4475 | 42% | -0,034% | -0,01 | 0,93 | 55% |
| móvel 2% | 5561 | 41% | -0,099% | -0,08 | 0,81 | 48% | 4475 | 45% | -0,025% | +0,00 | 0,95 | 42% |
| móvel 1R | 5561 | 37% | -0,113% | -0,10 | 0,76 | 72% | 4475 | 41% | -0,041% | -0,02 | 0,91 | 68% |
| móvel 1,5R | 5561 | 41% | -0,098% | -0,09 | 0,82 | 48% | 4475 | 45% | -0,016% | +0,00 | 0,97 | 43% |
| mínima 3 barras | 5561 | 32% | -0,116% | -0,10 | 0,60 | 100% | 4475 | 36% | -0,055% | -0,04 | 0,79 | 100% |
| mínima 6 barras | 5561 | 35% | -0,111% | -0,10 | 0,70 | 100% | 4475 | 39% | -0,054% | -0,03 | 0,84 | 100% |

### Carteira do robô (R$ 10 mil)

| saída | ops escolha | acerto escolha | total escolha | R$/ano escolha | pior queda escolha | ops fora | acerto fora | total fora | R$/ano fora | pior queda fora |
|---|---|---|---|---|---|---|---|---|---|---|
| fixo (atual) | 2050 | 42% | R$ -7.411 | R$ -2.974 | R$ -8.280 | 1392 | 45% | R$ -2.371 | R$ -1.253 | R$ -3.418 |
| empate +0,5% | 2658 | 20% | R$ -8.883 | R$ -3.565 | R$ -9.174 | 1787 | 24% | R$ -4.499 | R$ -2.378 | R$ -5.315 |
| empate +1% | 2236 | 33% | R$ -8.564 | R$ -3.436 | R$ -9.300 | 1478 | 36% | R$ -2.400 | R$ -1.269 | R$ -3.701 |
| empate +1,5% | 2102 | 38% | R$ -8.942 | R$ -3.588 | R$ -9.648 | 1415 | 41% | R$ -2.403 | R$ -1.270 | R$ -3.193 |
| empate 1R | 2126 | 36% | R$ -8.289 | R$ -3.326 | R$ -8.807 | 1438 | 39% | R$ -3.046 | R$ -1.610 | R$ -4.052 |
| móvel 0,5% | 4177 | 31% | R$ -13.640 | R$ -5.474 | R$ -13.808 | 2918 | 35% | R$ -5.559 | R$ -2.938 | R$ -6.092 |
| móvel 1% | 2898 | 34% | R$ -11.999 | R$ -4.815 | R$ -12.278 | 1919 | 38% | R$ -2.950 | R$ -1.559 | R$ -4.066 |
| móvel 1,5% | 2357 | 38% | R$ -10.375 | R$ -4.163 | R$ -10.688 | 1577 | 40% | R$ -4.143 | R$ -2.190 | R$ -5.188 |
| móvel 2% | 2154 | 40% | R$ -8.664 | R$ -3.477 | R$ -8.947 | 1444 | 43% | R$ -2.001 | R$ -1.057 | R$ -3.073 |
| móvel 1R | 2482 | 37% | R$ -11.138 | R$ -4.470 | R$ -11.508 | 1649 | 41% | R$ -2.056 | R$ -1.087 | R$ -3.611 |
| móvel 1,5R | 2120 | 40% | R$ -8.894 | R$ -3.569 | R$ -9.602 | 1446 | 43% | R$ -2.232 | R$ -1.180 | R$ -3.652 |
| mínima 3 barras | 3966 | 31% | R$ -14.341 | R$ -5.755 | R$ -14.571 | 2747 | 35% | R$ -5.978 | R$ -3.160 | R$ -6.429 |
| mínima 6 barras | 3080 | 35% | R$ -11.637 | R$ -4.670 | R$ -12.301 | 2083 | 38% | R$ -5.374 | R$ -2.841 | R$ -6.198 |

Melhor no período de escolha (carteira): **fixo (atual)** (R$ -7.411); fora da amostra: R$ -2.371.

## Pontuação técnica >= 9 (de 9)

2058 sinais (primeiro de cada ação no dia).

### Por operação (sem limite de capital)

| saída | ops escolha | acerto escolha | ret médio escolha | R médio escolha | PF escolha | saiu no stop escolha | ops fora | acerto fora | ret médio fora | R médio fora | PF fora | saiu no stop fora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixo (atual) | 1116 | 44% | -0,093% | -0,07 | 0,84 | 30% | 942 | 45% | -0,045% | -0,02 | 0,92 | 29% |
| empate +0,5% | 1116 | 22% | -0,127% | -0,08 | 0,69 | 67% | 942 | 25% | -0,048% | -0,02 | 0,87 | 65% |
| empate +1% | 1116 | 34% | -0,122% | -0,08 | 0,77 | 47% | 942 | 37% | -0,044% | -0,02 | 0,91 | 43% |
| empate +1,5% | 1116 | 40% | -0,113% | -0,08 | 0,80 | 36% | 942 | 42% | -0,061% | -0,03 | 0,88 | 35% |
| empate 1R | 1116 | 39% | -0,111% | -0,08 | 0,81 | 37% | 942 | 42% | -0,045% | -0,02 | 0,91 | 35% |
| móvel 0,5% | 1116 | 32% | -0,080% | -0,06 | 0,69 | 99% | 942 | 35% | -0,044% | -0,02 | 0,82 | 99% |
| móvel 1% | 1116 | 38% | -0,104% | -0,07 | 0,75 | 83% | 942 | 40% | -0,025% | -0,00 | 0,94 | 82% |
| móvel 1,5% | 1116 | 38% | -0,125% | -0,08 | 0,76 | 61% | 942 | 41% | -0,066% | -0,03 | 0,86 | 60% |
| móvel 2% | 1116 | 41% | -0,123% | -0,08 | 0,78 | 45% | 942 | 44% | -0,067% | -0,03 | 0,87 | 43% |
| móvel 1R | 1116 | 39% | -0,117% | -0,08 | 0,78 | 61% | 942 | 41% | -0,067% | -0,03 | 0,86 | 60% |
| móvel 1,5R | 1116 | 43% | -0,110% | -0,07 | 0,81 | 39% | 942 | 45% | -0,047% | -0,02 | 0,91 | 38% |
| mínima 3 barras | 1116 | 32% | -0,101% | -0,07 | 0,67 | 100% | 942 | 35% | -0,069% | -0,04 | 0,76 | 100% |
| mínima 6 barras | 1116 | 35% | -0,120% | -0,08 | 0,69 | 100% | 942 | 38% | -0,069% | -0,03 | 0,81 | 100% |

### Carteira do robô (R$ 10 mil)

| saída | ops escolha | acerto escolha | total escolha | R$/ano escolha | pior queda escolha | ops fora | acerto fora | total fora | R$/ano fora | pior queda fora |
|---|---|---|---|---|---|---|---|---|---|---|
| fixo (atual) | 859 | 44% | R$ -2.047 | R$ -821 | R$ -2.723 | 647 | 44% | R$ -2.368 | R$ -1.251 | R$ -3.813 |
| empate +0,5% | 931 | 22% | R$ -4.224 | R$ -1.695 | R$ -4.523 | 715 | 23% | R$ -2.817 | R$ -1.489 | R$ -3.777 |
| empate +1% | 881 | 34% | R$ -3.716 | R$ -1.491 | R$ -4.362 | 667 | 35% | R$ -1.944 | R$ -1.027 | R$ -3.450 |
| empate +1,5% | 863 | 40% | R$ -3.039 | R$ -1.219 | R$ -3.582 | 656 | 40% | R$ -2.719 | R$ -1.437 | R$ -3.795 |
| empate 1R | 868 | 40% | R$ -2.713 | R$ -1.089 | R$ -3.339 | 654 | 39% | R$ -2.297 | R$ -1.214 | R$ -3.653 |
| móvel 0,5% | 1069 | 31% | R$ -3.999 | R$ -1.605 | R$ -4.092 | 862 | 36% | R$ -816 | R$ -431 | R$ -1.617 |
| móvel 1% | 972 | 37% | R$ -4.086 | R$ -1.639 | R$ -4.229 | 737 | 39% | R$ -1.239 | R$ -655 | R$ -2.288 |
| móvel 1,5% | 912 | 38% | R$ -4.468 | R$ -1.793 | R$ -4.834 | 683 | 39% | R$ -2.571 | R$ -1.359 | R$ -3.365 |
| móvel 2% | 874 | 41% | R$ -3.572 | R$ -1.433 | R$ -4.151 | 663 | 42% | R$ -2.610 | R$ -1.379 | R$ -3.628 |
| móvel 1R | 915 | 39% | R$ -3.735 | R$ -1.499 | R$ -4.232 | 679 | 39% | R$ -2.406 | R$ -1.272 | R$ -3.079 |
| móvel 1,5R | 870 | 43% | R$ -2.910 | R$ -1.168 | R$ -3.694 | 654 | 43% | R$ -2.384 | R$ -1.260 | R$ -3.779 |
| mínima 3 barras | 1049 | 32% | R$ -4.066 | R$ -1.631 | R$ -4.350 | 832 | 34% | R$ -2.383 | R$ -1.259 | R$ -2.788 |
| mínima 6 barras | 983 | 36% | R$ -4.246 | R$ -1.704 | R$ -4.449 | 759 | 36% | R$ -3.082 | R$ -1.629 | R$ -3.891 |

Melhor no período de escolha (carteira): **fixo (atual)** (R$ -2.047); fora da amostra: R$ -2.368.

## Pontuação técnica >= 7 (de 9)

12518 sinais (primeiro de cada ação no dia).

### Por operação (sem limite de capital)

| saída | ops escolha | acerto escolha | ret médio escolha | R médio escolha | PF escolha | saiu no stop escolha | ops fora | acerto fora | ret médio fora | R médio fora | PF fora | saiu no stop fora |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixo (atual) | 6864 | 43% | -0,068% | -0,07 | 0,88 | 38% | 5652 | 46% | -0,002% | +0,01 | 1,00 | 33% |
| empate +0,5% | 6864 | 22% | -0,100% | -0,09 | 0,74 | 71% | 5652 | 26% | -0,033% | -0,01 | 0,91 | 66% |
| empate +1% | 6864 | 34% | -0,091% | -0,08 | 0,81 | 52% | 5652 | 38% | -0,022% | -0,00 | 0,95 | 46% |
| empate +1,5% | 6864 | 39% | -0,085% | -0,08 | 0,84 | 43% | 5652 | 43% | -0,012% | +0,01 | 0,98 | 37% |
| empate 1R | 6864 | 37% | -0,080% | -0,08 | 0,85 | 47% | 5652 | 40% | -0,014% | +0,00 | 0,97 | 41% |
| móvel 0,5% | 6864 | 31% | -0,093% | -0,09 | 0,64 | 99% | 5652 | 35% | -0,049% | -0,03 | 0,79 | 99% |
| móvel 1% | 6864 | 35% | -0,110% | -0,09 | 0,73 | 82% | 5652 | 38% | -0,036% | -0,01 | 0,91 | 78% |
| móvel 1,5% | 6864 | 39% | -0,098% | -0,09 | 0,80 | 61% | 5652 | 42% | -0,028% | -0,00 | 0,94 | 56% |
| móvel 2% | 6864 | 41% | -0,091% | -0,08 | 0,83 | 49% | 5652 | 45% | -0,019% | +0,01 | 0,96 | 43% |
| móvel 1R | 6864 | 37% | -0,103% | -0,10 | 0,78 | 73% | 5652 | 41% | -0,040% | -0,02 | 0,91 | 69% |
| móvel 1,5R | 6864 | 41% | -0,086% | -0,08 | 0,84 | 49% | 5652 | 45% | -0,009% | +0,01 | 0,98 | 44% |
| mínima 3 barras | 6864 | 31% | -0,118% | -0,10 | 0,60 | 100% | 5652 | 36% | -0,052% | -0,04 | 0,80 | 100% |
| mínima 6 barras | 6864 | 35% | -0,114% | -0,10 | 0,69 | 100% | 5652 | 39% | -0,050% | -0,03 | 0,85 | 100% |

### Carteira do robô (R$ 10 mil)

| saída | ops escolha | acerto escolha | total escolha | R$/ano escolha | pior queda escolha | ops fora | acerto fora | total fora | R$/ano fora | pior queda fora |
|---|---|---|---|---|---|---|---|---|---|---|
| fixo (atual) | 2180 | 42% | R$ -6.403 | R$ -2.569 | R$ -7.429 | 1517 | 44% | R$ -2.043 | R$ -1.080 | R$ -4.080 |
| empate +0,5% | 2904 | 21% | R$ -8.895 | R$ -3.570 | R$ -9.210 | 1956 | 23% | R$ -4.598 | R$ -2.430 | R$ -5.507 |
| empate +1% | 2403 | 33% | R$ -7.282 | R$ -2.922 | R$ -8.401 | 1617 | 35% | R$ -2.538 | R$ -1.341 | R$ -4.302 |
| empate +1,5% | 2243 | 38% | R$ -8.086 | R$ -3.245 | R$ -8.961 | 1538 | 41% | R$ -2.171 | R$ -1.148 | R$ -3.744 |
| empate 1R | 2272 | 36% | R$ -7.268 | R$ -2.916 | R$ -8.048 | 1569 | 38% | R$ -2.719 | R$ -1.437 | R$ -4.533 |
| móvel 0,5% | 4883 | 31% | R$ -15.664 | R$ -6.286 | R$ -15.823 | 3406 | 34% | R$ -6.826 | R$ -3.608 | R$ -7.306 |
| móvel 1% | 3229 | 34% | R$ -12.892 | R$ -5.173 | R$ -13.176 | 2167 | 38% | R$ -4.073 | R$ -2.153 | R$ -4.865 |
| móvel 1,5% | 2566 | 38% | R$ -9.340 | R$ -3.748 | R$ -9.695 | 1735 | 39% | R$ -4.286 | R$ -2.265 | R$ -5.308 |
| móvel 2% | 2322 | 40% | R$ -8.077 | R$ -3.241 | R$ -8.739 | 1583 | 42% | R$ -2.190 | R$ -1.157 | R$ -4.013 |
| móvel 1R | 2718 | 37% | R$ -10.783 | R$ -4.327 | R$ -11.152 | 1821 | 40% | R$ -3.147 | R$ -1.663 | R$ -4.657 |
| móvel 1,5R | 2282 | 41% | R$ -8.458 | R$ -3.394 | R$ -9.489 | 1580 | 43% | R$ -2.161 | R$ -1.142 | R$ -4.156 |
| mínima 3 barras | 4629 | 31% | R$ -16.559 | R$ -6.645 | R$ -16.858 | 3174 | 34% | R$ -6.613 | R$ -3.495 | R$ -7.094 |
| mínima 6 barras | 3447 | 34% | R$ -11.901 | R$ -4.775 | R$ -12.418 | 2368 | 37% | R$ -5.963 | R$ -3.152 | R$ -7.034 |

Melhor no período de escolha (carteira): **fixo (atual)** (R$ -6.403); fora da amostra: R$ -2.043.

## Método

Estudo do stop móvel no stock picking (day trade), nas barras M5 do histórico do MT5.

Entrada: a regra do robô ao vivo (src/stocker/picking/rules.py, versão 2), avaliada a cada
barra M5 fechada das 10:25 às 11:55 (o robô varre das 10:30 às 12:00), SEM o ponto de
notícia, que não existe no histórico: pontuação técnica máxima 9. Compra na abertura da
barra seguinte ao sinal (o robô compra a mercado no fechamento dela); stop inicial na
mínima da faixa de abertura (10:00-10:15), no máximo 3% abaixo do preço; zera às 16:30.

Saídas comparadas (todas zeram às 16:30 se o stop não for atingido):
- fixo: o stop inicial o dia todo (o robô hoje);
- empate +X%: quando a máxima atinge entrada x (1 + X), o stop sobe para a entrada;
- empate 1R: idem quando o ganho chega ao risco inicial (R = entrada - stop inicial);
- móvel X%: stop = maior máxima desde a entrada x (1 - X), nunca desce;
- móvel kR: stop = maior máxima desde a entrada - k x R, nunca desce;
- mínima N barras: stop = menor mínima das últimas N barras fechadas, nunca desce.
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
