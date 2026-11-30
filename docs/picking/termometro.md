# Termômetro de mercado (WIN às 09:40)

Escolha: 03/05/2023 a 31/12/2024. Fora da amostra: 01/01/2025 a 29/11/2026. Regra base: tendência + volume, carrega com stop móvel 2,5 ATR até 20 dias. Carteira de R$ 10 mil, custo 0,05% ida e volta, sem IR. "Sem 26/10" exclui as operações que estavam abertas no choque pós-eleição de 26/10/2026.

Dias bloqueados por limite: WIN < +0.0%: 50% dos pregões, WIN < -0.5%: 17% dos pregões, WIN < -1.0%: 4% dos pregões, WIN < -2.0%: 0% dos pregões

| variante | escolha R$/ano | escolha por ano | FA R$/ano | FA por ano | FA sem 26/10 R$/ano | FA pior queda | FA pior queda sem 26/10 | operadas FA |
|---|---|---|---|---|---|---|---|---|
| sem termômetro | R$ +2.246 | 2023: R$ +1.803, 2024: R$ +1.941 | **R$ +1.788** | 2025: R$ +1.989, 2026: R$ +1.428 | R$ +1.788 | R$ 1.281 | R$ 1.281 | 183 |
| não compra se WIN < +0.0% | R$ +2 | 2023: R$ +1.013, 2024: R$ -1.009 | **R$ +1.771** | 2025: R$ +1.680, 2026: R$ +1.703 | R$ +1.771 | R$ 921 | R$ 921 | 131 |
| não compra se WIN < -0.5% | R$ +1.807 | 2023: R$ +1.820, 2024: R$ +1.192 | **R$ +2.597** | 2025: R$ +3.265, 2026: R$ +1.697 | R$ +2.597 | R$ 1.224 | R$ 1.224 | 152 |
| não compra se WIN < -1.0% | R$ +2.222 | 2023: R$ +1.803, 2024: R$ +1.902 | **R$ +1.594** | 2025: R$ +2.164, 2026: R$ +882 | R$ +1.594 | R$ 1.751 | R$ 1.751 | 179 |
| não compra se WIN < -2.0% | R$ +2.246 | 2023: R$ +1.803, 2024: R$ +1.941 | **R$ +1.788** | 2025: R$ +1.989, 2026: R$ +1.428 | R$ +1.788 | R$ 1.281 | R$ 1.281 | 183 |
| não compra e vende carregadas se WIN < -1.0% | R$ +1.818 | 2023: R$ +1.452, 2024: R$ +1.579 | **R$ +1.076** | 2025: R$ +1.503, 2026: R$ +552 | R$ +1.076 | R$ 1.448 | R$ 1.448 | 192 |
| não compra e vende carregadas se WIN < -2.0% | R$ +1.783 | 2023: R$ +1.803, 2024: R$ +1.170 | **R$ +1.929** | 2025: R$ +1.989, 2026: R$ +1.698 | R$ +1.929 | R$ 1.281 | R$ 1.281 | 184 |

Backtest do termômetro de mercado no stock picking (critérios de gráfico, sem notícias).

Termômetro: variação do mini-índice contínuo (WIN, dados/win_m5.csv) às 09:40 (fechamento
da barra das 09:35) sobre o último fechamento do pregão anterior. O WIN abre às 09:00,
uma hora antes das ações, e antecipa a abertura delas (correlação ~0,94 com o gap
mediano das ações).

Regra base: tendência + volume, carrega com stop móvel 2,5 ATR por até 20 dias.
Variantes: não comprar no dia se o termômetro estiver abaixo de um limite; e/ou vender
as posições carregadas na abertura das ações nesses dias.

Período: o histórico M5 do WIN começa em 05/2023. Escolha: 05/2023 a 12/2024; Fora da
amostra: 2025 até ontem. Resultados por ano em R$ (carteira de R$ 10 mil), com e sem as
operações que estavam abertas no choque de 26/10/2026.
