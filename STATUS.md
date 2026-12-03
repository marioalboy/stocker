# Status do projeto (30/11/2026)

## O que já existe
- Projeto Python com estratégia de exemplo (cruzamento de médias), gestão de risco,
  backtest e conexão com MetaTrader 5 com trava de conta demo. 14 testes passando.
- Resolução automática do contrato vigente do WIN.

## O que descobrimos
- **A Rico não oferece MetaTrader 5** e **não disponibiliza a ProfitDLL**: nenhum programa
  externo (Python) consegue enviar ordens na Rico.
- O contrato da Rico permite envio automatizado de ordens pelas plataformas.
- **ProfitPRO** (R$ 160/mês, isenção com 10 minicontratos/mês com RLP ativo) faz
  automação de estratégias em NTSL, mas não otimiza parâmetros.
- **ProfitULTRA** (R$ 299,90/mês, isenção com 2.000 minicontratos/mês) tem otimização de
  parâmetros; não compensa, porque o Python faz isso com validação fora da amostra.
- A conexão MT5 do projeto fica guardada caso se mude para uma corretora com MT5 (ex.: Genial).

## Decisão tomada (30/11/2026)
- **Caminho B:** conta nova na **Clear** (grupo XP), que oferece MetaTrader 5. O robô
  executa direto pelo Python e a conexão MT5 já feita continua valendo.
- A conta de day trade fica separada dos investimentos tradicionais (Rico).
- Custos da Clear: ver `docs/custos_clear.md` (corretagem zero; MT5 real grátis com volume
  mínimo de minicontratos e RLP ativo; demo R$ 9,90/mês).

## Acesso à Clear testado (30/11/2026)
- Projeto no Windows em `C:\projetos\stocker` (clone deste repositório), Python 3.13,
  MetaTrader5 5.0.6231; testes passam lá também.
- `stocker check`: conta demo `ClearInvestimentos-DEMO`, netting, Algo Trading ligado;
  `WIN$AUTO` -> `WINZ26`, ponto R$ 0,20; servidor no horário de Brasília.
- Ordem de teste na demo: compra e zeragem de 1 WINZ26, execução em ~17 ms.
- Histórico disponível: `WIN$N` em M5 desde 05/2023 (limite de 99.999 barras do
  terminal); diário (WIN e PETR4) desde 11/2021. Séries contínuas: `WIN$`, `WIN$D`, `WIN$N`.

## Dados para backtest (30/11/2026)
- `stocker export` baixa o histórico do MT5 para CSV (substitui o item 3 abaixo).
- Exportados `WIN$` M5 (99.998 barras, 05/2023 a 11/2026) e PETR4 D1 (1.247 barras,
  11/2021 a 11/2026) em `dados/` (fora do git).
- Primeiro backtest com os parâmetros padrão: `opening_range` no WIN deu R$ 3.209,60 em
  513 operações (acerto 39%, drawdown R$ 2.683,20); `rsi2` na PETR4 deu R$ -1.265,00 em
  32 operações. Nenhum dos dois é bom o bastante: falta o item 2.
- Git no Windows: o do GitHub Desktop (`%LOCALAPPDATA%\GitHubDesktop\app-*\resources\app\git\cmd`),
  fora do PATH.

## Otimização walk-forward no WIN (30/11/2026)
`stocker optimize`: treino 12 meses, teste 3 meses, custo R$ 1,50/lado; fora da amostra
de 06/2024 a 11/2026. Relatórios em `docs/otimizacao/`.

| Estratégia | Walk-forward (fora da amostra) | Parâmetros fixos no mesmo período |
|---|---|---|
| `opening_range` M5 | R$ -2.610 (PF 0,88) | R$ +2.568 (PF 1,12, config) |
| `bollinger_vwap` M5 | R$ -4.891 (PF 0,87) | R$ -8.783 (padrão) |
| `adx_trend` M15 | R$ +1.674 (PF 1,05) | R$ +1.540 (padrão) |
| `adx_trend` M5 | R$ +4.724 (PF 1,15, Sharpe 0,81) | R$ +341 (padrão) |

- `bollinger_vwap` perde com qualquer combinação: descartar no WIN.
- `opening_range`: otimizar piora (sinal de ajuste ao ruído). O `max_range` em pontos
  absolutos não acompanha a alta do índice (~105 mil → ~178 mil) e zera as entradas em
  2026; precisa virar relativo (ex.: em ATRs ou % do preço).
- `adx_trend` M5 é a única candidata: região estável `adx_period` 20, `adx_min` 30–35
  positiva no histórico inteiro. Mas a vantagem é fina: com a grade menor (36
  combinações) o walk-forward deu R$ +8.203; com a ampliada (80), R$ +4.724; com custo
  dobrado (R$ 3,00/lado), R$ +2.578 (PF 1,09). Os parâmetros escolhidos mudam bastante
  de uma janela para outra.

## Só comprado x os dois lados no `adx_trend` M5 (30/11/2026)
Walk-forward fora da amostra, 06/2024–11/2026 (`stocker optimize --long-only`):

| | Custo R$ 1,50/lado | Custo R$ 3,00/lado |
|---|---|---|
| Os dois lados | R$ +4.724, PF 1,15, Sharpe 0,81, DD R$ 2.840 | R$ +2.578, PF 1,09, Sharpe 0,46, DD R$ 3.008 |
| Só comprado | R$ +2.600, PF 1,17, Sharpe 0,64, DD R$ 1.760 | R$ +2.925, PF 1,20, Sharpe 0,72, DD R$ 1.703 |

- A vantagem dos dois lados no total vem das 3 primeiras janelas (06/2024–02/2025);
  de 06/2025 em diante soma só R$ +186. Só comprado: positivo em 6 de 10 janelas e
  R$ +3.754 de 12/2024 em diante.
- A venda não mostrou ganho robusto: com custo maior, só comprado ganha mais, e o
  drawdown é sempre menor. O período é de alta do índice; isso favorece as compras.
- Risco: no WIN (futuro, alavancado) o comprado também pode perder mais que a margem;
  a proteção vem do stop na corretora, da perda máxima diária e de operar só intraday.

Decisão (30/11/2026): `allow_short: false` e `max_volume: 1` no config da demo.

## Só de manhã x dia todo, só comprado (30/11/2026)
Walk-forward 06/2024–11/2026, custo R$ 1,50/lado. As 4 janelas foram definidas antes de
rodar (`--entry-end`/`--flatten-at`):

| Entradas até / zeragem | Walk-forward | PF | Sharpe | DD | Backtest com o config (05/2023–11/2026) |
|---|---|---|---|---|---|
| 17:00 / 17:45 (dia todo) | R$ +2.600 | 1,17 | 0,64 | R$ 1.760 | R$ +9.866, 406 op., DD R$ 827 |
| 11:00 / 12:00 | R$ +1.450 | 1,13 | 0,44 | R$ 2.281 | R$ +7.531, 200 op., DD R$ 731 |
| **12:00 / 12:30** | **R$ +5.861** | **1,50** | **1,47** | **R$ 1.342** | R$ +8.277, 265 op., DD R$ 874 |
| 12:30 / 13:30 | R$ +4.426 | 1,33 | 1,14 | R$ 1.461 | R$ +7.742, 281 op., DD R$ 1.007 |

- 12:00/12:30 com custo dobrado: R$ +3.634, Sharpe 0,97. Perdeu nas 3 primeiras janelas
  (06/2024–02/2025, R$ -966) e ganhou nas 7 seguintes (R$ +6.827).
- Ressalva: escolher a melhor de 4 janelas também é escolha olhando os dados; a vizinha
  (12:30/13:30) também é boa, o que reduz a chance de ser acaso.
- Backtest: stop atingido com salto de preço agora executa na abertura da barra, não no
  nível do stop. Não mudou nenhum resultado do WIN (o stop de 600 pontos quase nunca é
  atingido por salto intradiário).

## Só de manhã com venda (01/12/2026)
Mesma janela 12:00/12:30, comprado e vendido (`docs/otimizacao/adx_trend_m5_manha_12h*.md`;
rodado com cópia do config com `allow_short: true`, pois o `optimize` segue o config).

| | Walk-forward R$ 1,50 | Walk-forward R$ 3,00 | Config fixo (ADX 20/30, ATR 2,0), R$ 1,50 |
|---|---|---|---|
| Só comprado | R$ +5.861, Sharpe 1,47, DD R$ 1.342 | R$ +3.634, DD R$ 1.504 | R$ +6.583, PF 1,82, DD R$ 701 |
| Dois lados | R$ +10.051, Sharpe 1,72, DD R$ 1.587 | R$ +6.853, DD R$ 1.836 | R$ +6.647, PF 1,37, DD R$ 1.215 |

Config fixo por ano, R$ 1,50/lado (só comprado → dois lados): 06–12/2024 R$ -158 → +67;
2025 R$ +2.672 → +1.514; 2026 R$ +4.069 → +5.067. Pior queda do ano quase dobra.
- No walk-forward (parâmetros reescolhidos a cada 3 meses) a venda ajuda nos 3 anos.
- Com os parâmetros fixos que o robô usa, a venda soma ~R$ +65 em 2,5 anos, perde em
  2025 e quase dobra o drawdown. O ganho do walk-forward vem de outros parâmetros
  (ADX 10/35 em 2024–2025), não do robô como está.

Decisão (30/11/2026): demo só de manhã (entradas até 12:00, zeragem 12:30).

## BOVA11 em vez de WIN (30/11/2026)
Mesma estratégia (`adx_trend` M5, só comprado, manhã), 200 cotas (~R$ 35 mil, o tamanho
de 1 WIN), stop R$ 0,60 (~0,34%), dados de 05/2023 a 11/2026 (`stocker export BOVA11 M5`):

| Custo por cota por lado | Backtest | Walk-forward 06/2024–11/2026 |
|---|---|---|
| R$ 0,02 (R$ 4 por lado) | R$ +182, DD R$ 1.172 | R$ +308, PF 1,07 |
| R$ 0,05 (R$ 10 por lado) | R$ -2.758 | R$ -1.508 |

- Não funciona: o custo no BOVA11 é um % do valor negociado (emolumentos de day trade +
  tick de R$ 0,01 em ~R$ 175) e fica várias vezes maior que o do WIN para o mesmo
  tamanho; o ganho bruto também é menor.
- Comprar e segurar 200 cotas de BOVA11: R$ +14.968 desde 05/2023 (+74%), R$ +11.366
  desde 06/2024, com queda máxima de R$ 8.812 no caminho.
- A série `WIN$` do MT5 é **ajustada** pelas rolagens (05/2023 aparece a ~152 mil, com o
  índice a ~105 mil): diferenças intradiárias são reais, mas o nível de preço antigo não.

## Swing trade do BOVA11 com stop móvel (30/11/2026)
Ideia do usuário: só comprado, sem alavancagem, R$ 10 mil, stop que sobe com o preço.
Simulado no diário (`src/stocker/swing.py`, `scripts/estudo_swing.py`, relatórios em
`docs/swing/`): stop X% abaixo do maior fechamento desde a entrada, executado como
ordem na corretora (salto na abertura sai na abertura); entrada por rompimento da
máxima de N dias ou cruzamento da média de N dias; dinheiro parado rende CDI; custo
0,05% por lado. Fora da amostra: escolhe com 5 anos, testa no ano seguinte.

| Por ano, sobre R$ 10 mil | Estratégia (fora da amostra) | Comprar e segurar | Só CDI |
|---|---|---|---|
| BOVA11 2018–2026 | -0,4% (R$ -38), pior queda 36% | +10,0% (R$ +998), queda 47% | +9,1% (R$ +915) |
| idem, sem o negócio a R$ 140 de 26/10/2026 | +2,2% (R$ +220), queda 36% | | |
| Ibovespa 2005–2026 (otimista: sem saltos na abertura) | +9,8% (R$ +975), queda 17% | +9,2% (R$ +923), queda 60% | +10,6% (R$ +1.061) |

- Não supera o CDI em nenhum cenário, nem com os parâmetros escolhidos olhando o
  histórico inteiro (melhor no BOVA11: +9,5% ao ano contra 9,8% do CDI). Sem o CDI no
  dinheiro parado, o Ibovespa cai para +4,8% ao ano.
- 26/10/2026: o Ibovespa caiu 13,9% no dia; o BOVA11 registra abertura a R$ 140 (-30%),
  que derrubaria um stop muito abaixo do nível. Real ou não, é o risco de salto.
- **Com venda a descoberto também** (`--short`; espelho da compra, garantia rendendo CDI,
  aluguel 1% ao ano): BOVA11 2018–2026 fora da amostra -2,6% ao ano (R$ -255 sobre
  R$ 10 mil), pior queda 43%; sem o negócio a R$ 140, 0,0% e queda 32%; aluguel 3%:
  -2,8%. Ibovespa 2005–2026: +9,5% ao ano, queda 38% (só compra: +9,8%, queda 17%).
  As vendas somam de -0,8% a +2,9% ao ano conforme os parâmetros, contando o CDI da
  garantia. A venda não melhora o resultado e aumenta a pior queda.
- **Robô ligado em 01/2024 com R$ 10 mil** (`--robo-desde 2024-01-01`; parâmetros
  reescolhidos todo janeiro com os 5 anos anteriores), até 27/11/2026:

  | | Valor final | Ganho por ano | Pior queda |
  |---|---|---|---|
  | Só compra | R$ 8.322 (sem o negócio a R$ 140: R$ 10.451) | -6,1% (+1,5%) | R$ 3.972 (R$ 1.867) |
  | Compra e venda | R$ 7.894 (sem o negócio a R$ 140: R$ 9.914) | -7,8% (-0,3%) | R$ 4.189 (R$ 2.170) |
  | Comprar e segurar | R$ 13.442 | +10,7% | R$ 3.379 |
  | Só CDI | R$ 14.251 | +12,9% | R$ 0 |
- Dados: Yahoo (Ibovespa desde 2000, BOVA11 desde 2013) e CDI do Banco Central
  (`scripts/baixar_dados_swing.py`); o MT5 da Clear só tem 5 anos de diário.

## Robô do WIN ligado em 01/2024 com R$ 10 mil (30/11/2026)
Config atual (`adx_trend`, só comprado, entradas até 12:00, zeragem 12:30, 1 contrato),
até 27/11/2026; `stocker backtest --start`, relatório do optimize por ano e
`scripts/robo_win_capital.py` (IR de day trade 20% por mês com compensação de prejuízo;
CDI sobre a garantia com IR médio de 17,5%, se a Clear aceitar Tesouro como garantia).

| | 2024 | 2025 | 2026 | Por ano | R$ 10 mil viram |
|---|---|---|---|---|---|
| Backtest (parâmetros do config), bruto | R$ +523 | R$ +2.672 | R$ +4.069 | R$ +2.498 | |
| idem, líquido de IR + CDI da garantia | R$ +1.259 | R$ +3.524 | R$ +4.806 | R$ +3.298 | R$ 19.590 |
| Fora da amostra (desde 06/2024), bruto | R$ -737 | R$ +2.521 | R$ +4.077 | R$ +2.016 | |
| idem, líquido de IR + CDI da garantia | R$ +160 | R$ +3.365 | R$ +4.681 | R$ +2.822 | R$ 18.206 |
| Só CDI, líquido de IR | | | | ~R$ +1.200 | ~R$ 13.500 |

- Pior queda do robô: R$ 874 (backtest), R$ 1.342 (fora da amostra). Custo dobrado
  (R$ 3/lado): backtest R$ +6.619, fora da amostra R$ +3.634 no período.
- 2024 foi fraco (fora da amostra começa em 06/2024 e perde R$ 737); 2025 e 2026 bons.

## Teste na demo (desde 30/11/2026)
- `config/config.yaml` local: só WIN$AUTO M5 com `adx_trend` (`adx_period` 20,
  `adx_min` 30, `atr_period` 14, `atr_mult` 2), `dry_run: false`; PETR4/rsi2 fora.
- Referência no backtest (05/2023–11/2026, custo R$ 1,50/lado): 810 operações,
  R$ +8.258,60, acerto 38%, drawdown R$ 2.341,40 (~1 operação por pregão, ~R$ 10 cada).
- O robô ao vivo passou a buscar no mínimo 500 barras: com 123, o ADX ainda não tinha
  convergido e a posição divergia do backtest em 2,6% das barras.
- Como avaliar: com média de ~R$ 10 por operação, o P&L da demo leva meses para
  dizer algo. O teste útil é conferir operação por operação: reexportar o período,
  rodar o backtest e comparar entradas/saídas com o log (`logs/stocker.log`).
- O WINZ26 vence em dezembro; a rolagem automática para o WING27 entra no teste.

## Stock picking por notícias, direto na demo (30/11/2026)
Decisão: não ligar o robô do WIN antes de ter uma estratégia realmente vencedora, e testar
uma nova ideia: day trade de ações líquidas guiado por notícias e pela tendência inicial
do dia. Sem backtest (as notícias do passado não são reproduzíveis); avaliação na demo.

- Regras fixadas antes do teste (`src/stocker/picking/rules.py`): notícias desde o
  fechamento anterior (Google Notícias + fatos relevantes/comunicados da CVM) às 09:40,
  classificadas pelo Claude (`claude-opus-5-5`); faixa 10:00–10:15; compra no fechamento
  M5 acima da máxima da faixa e do fechamento anterior, até 12:00, só com notícia
  positiva de relevância media/alta; stop na mínima da faixa (até 3%); zera 16:30;
  parada do dia em R$ 300.
- Regras adicionais do usuário (30/11): só ações do Ibovespa; mais de 2 posições,
  desde que as abertas somem no máximo R$ 10 mil (`max_total`); cada compra até R$ 5 mil
  em lotes de 100. O usuário queria fracionário para as ações em que 1 lote passa de
  R$ 5 mil, mas o MT5 da Clear não tem o mercado fracionário de ações (não existem
  VALE3F, PETR4F...; só BOVA11F e FIND11F); decisão: comprar 1 lote se couber no total.
- Universo: carteira do dia do Ibovespa via site da B3 (76 ações em 30/11; 74 depois de
  deixar uma por empresa: saem PETR3 e BBDC3). Todas existem no MT5 da Clear e têm
  código CVM (cadastro da B3, em `diario/cache`). Nomes ambíguos (Vale, B3, Rumo, TIM,
  Porto Seguro...) são buscados só pelo ticker no Google Notícias.
- Custo da API: com 74 ações, até ~74 chamadas por dia ao Claude (só as que têm
  notícia); estimativa grosseira de US$ 2 a 5 por dia com `effort: medium`. Desde
  30/11 o padrão é `effort: low` (menos raciocínio por chamada, custo menor).
- Diário em SQLite (`diario/stocker.db`, decisão de 30/11: um arquivo, sem servidor;
  PostgreSQL só se o robô for para uma VPS ou houver vários robôs gravando): universo,
  cada notícia, o que o Claude recebeu e respondeu (com tokens), sinais, resultados real
  e simulado, e as barras M5 do dia de todo o universo (~0,7 MB/dia). A comparação
  "notícia positiva x sem notícia" sai dos mesmos dias; as barras permitem testar outros
  rankings e stops depois. Backup diário para uma pasta do Google Drive para desktop
  (`backup_dir`); `stocker diario exportar` gera CSVs para o Excel.
- Ranking (30/11): fica a ordem de chegada (o primeiro rompimento com notícia boa leva o
  capital; na mesma barra, relevância alta antes de media e depois o rompimento mais
  forte). Reavaliar depois de algumas semanas com os dados do diário.
- Teste em dry-run com as barras reais de 30/11 (notícias forçadas a neutra): 9 das 15
  ações romperam a faixa; 5 bateram no stop até 15h. Sinal de rompimento sozinho é comum
  e fraco; a tese é que a notícia separa os bons.
- Critério para chamar de vencedora (o mesmo de antes): depois de custos e IR, bater o
  CDI; positiva na maioria dos meses; ≥100 operações antes de concluir. Quantas compras
  por dia saem (notícia positiva + rompimento) só a demo vai dizer; o grupo "sem
  notícia" acumula amostra mais rápido.
- Falta: chave da API da Anthropic (`ANTHROPIC_API_KEY`) no Windows.

### Regra 2: ranking por pontuação (vale a partir de 01/12/2026)
- Motivo: os estudos de gráfico (docs/picking) mostraram que comprar o primeiro
  rompimento não bate o BOVA11; o componente mais forte foi a força relativa, e momento
  venceu "comprar abaixo da média" (descartado pelo usuário). O usuário quer "atrasar a
  compra a comprar errado" e não esperar até 12:00 se a ação já atingiu o gatilho.
- Regra (detalhes no docstring de `picking/rules.py`): elimina fora da tendência (MM50),
  notícia negativa, preço na faixa, stop > 3%; pontua força relativa 60d x BOVA11 (3),
  espaço ≥ 2R, volume da faixa ≥ 1,5x (mediana desde 03/12), VWAP, abertura, gap moderado, perto da máxima
  (1 cada), notícia positiva (1/2); compra ≥ 8 de 11 a partir das 10:30, a melhor
  primeiro; risco ≤ 2% de R$ 10 mil por operação. Classificador: proventos, OPA e
  recomendações passam a neutra/baixa.
- Pesos e mínimo escolhidos a priori, NÃO calibrados. Com as barras reais de 30/11 às
  10:30: 19 de 74 ações em tendência; 3 com 8 pontos (GGBR4, TIMS3, GOAU4).
- A tabela `avaliacoes` grava a pontuação de todas as ações a cada barra; com algumas
  semanas, calibrar pesos e mínimo (fora da amostra) com os dados da demo.

### Volume da faixa contra a MEDIANA (a partir de 03/12/2026)
- O ponto `volume` quase nunca saía: a média de 20 pregões do volume da faixa
  10:00-10:15 era puxada por dias atípicos (13/11, 27/11, 03/11). Para a ação típica, a
  média ficava 1,43x acima da mediana; na RAIL3, 19x (11/11 teve 239x o normal). "1,5x a
  média" virava cerca de 2,1x o volume normal. Agora é 1,5x a MEDIANA dos 20 pregões
  (decisão do usuário em 02/12). Única mudança de regra no meio do teste; separar
  antes e depois de 03/12 ao calibrar.
- Se a mediana não performar bem, testar a MÉDIA APARADA (ex.: sem os 10% maiores e
  menores dias) antes de voltar à média simples.
- Mesma data: corrigido o contexto diário atrasado um dia (gap, MM50, força relativa e
  resistência usavam o fechamento de anteontem em 01/12 e 02/12). Ver
  docs/pendencias_2026-12-02.md.

### Observação depois das 12:00 (a partir de 02/12/2026)
- Pedido do usuário (01/12): durante o teste, medir se valeria comprar depois de
  `entry_end` (12:00), para um ajuste futuro. As compras não mudam.
- De 12:00 a `observe_until` (15:30), o robô segue avaliando com as mesmas regras e grava
  em `sinais`, sem ordem, a ação que atingiria o gatilho (`acao = 'observacao'`, uma por
  ação no dia, quantidade de referência com R$ 10 mil livres). O relatório das 16:30
  simula o resultado até a zeragem (`resultados.resultado_sim`) e loga o total à parte.
- A tabela `avaliacoes` passa a ter também as barras da tarde (calibração).
- Comparar depois de algumas semanas: observações da tarde x compras da manhã, por
  resultado simulado. Lembrar que à tarde sobra menos tempo até a zeragem.

### Os dois robôs na demo (a partir de 01/12/2026)
- A tarefa do agendador (`scripts/agendador/stocker_diario.ps1`) roda em paralelo o
  stock picking e o mini-índice (`stocker run --sair-no-fim`: adx_trend M5, só comprado,
  entradas até 12:00, zeragem 12:30). Cada um é reiniciado se cair; o MT5 fecha quando
  os dois terminam.
- Mesma conta, mesmo `magic` (260001). As posições são por ativo, então um robô não mexe
  na do outro. Mas as duas paradas do dia (R$ 300 cada) olham o patrimônio da CONTA: a
  perda de um robô conta para o outro, e um prejuízo de R$ 300 somando os dois para os
  dois no dia.

### Estratégia de saída: estudar DEPOIS da fase de teste (anotado em 03/12/2026)
As regras da demo seguem congeladas; nada disto muda o robô agora.

O que motivou: em 03/12 as três compras (RDOR3 10:35, FLRY3 10:55, ASAI3 11:30) chegaram a
somar cerca de +R$ 95 às 11:25 (RDOR3 +1,5% e FLRY3 +1,3%, mais de 1R cada) e ainda
estavam em +R$ 65 às 12:45; devolveram tudo à tarde e as três saíram no stop: R$ -91 no
dia. Hoje a saída é só o stop fixo ou a zeragem das 16:30, e isso não parece bom.

Já estudado (`scripts/estudo_picking_saidas.py`, carteira de R$ 10 mil, nota >= 8,
escolha 07/2022-12/2024, fora da amostra 01/2025-11/2026):
- Stop móvel (%, kR, mínima de N barras): pior que o fixo em todas as variantes
  (`docs/picking/stop_movel.md`). Descartado.
- Zero a zero (empate 1R, +0,5%, +1%, +1,5%): também pior que o fixo. Empate 1R: R$ -8.289
  na escolha e R$ -3.046 fora, contra R$ -7.411 e R$ -2.371 do fixo
  (`docs/picking/stop_movel.md`). Corta mais ganhadores do que salva.
- Alvo (stop gain): o único que melhorou. Alvo 1R: R$ -5.171 na escolha e R$ -1.132 fora;
  +1,5%: R$ -5.608 e R$ -936 (`docs/picking/stop_gain.md`). Mas continua negativo: a
  entrada não tem vantagem (PF 0,86 a 0,99 no fixo), e a saída só reduz a perda.
- Limitações desses estudos: sem o ponto de notícia (não existe no histórico), universo
  atual do Ibovespa (sobrevivência), resultado no período todo e não por ano.

A testar depois da fase de teste, no mesmo script e com resultado POR ANO:
1. Saída por horário: zerar às 12:30, 13:00, 14:00 ou 15:00 em vez de 16:30 (em 03/12 a
   virada veio depois das 13:00). Ainda não testado.
2. Saída por perda da VWAP do dia ou da mínima da faixa de abertura depois de 12:00.
3. Saída pelo mercado: zerar quando o BOVA11 (ou o WIN) perde a abertura do dia.
4. Combinações: alvo 1R ou +1,5% com zeragem por horário; meia posição no alvo 1R e o
   resto no stop ou no horário.
5. Refazer o zero a zero com as operações reais da demo (que têm o ponto de notícia), para
   ver se o resultado do histórico se repete.

## Próximos passos
(A lista abaixo foi escrita para o caminho A; os itens 3 e 4, de Profit/NTSL, deixam de
valer, e os dados históricos passam a vir do próprio MT5.)
1. ~~Implementar as estratégias candidatas~~ (feito em 30/11/2026: `opening_range`,
   `bollinger_vwap`, `adx_trend`, `rsi2`; backtest com zeragem e janela de entradas;
   opção `day_trade: false` para o IFR(2) dormir posicionado).
2. ~~Otimização de parâmetros com validação fora da amostra e tabela comparativa~~
   (feito em 30/11/2026; ver acima). Seguem: `max_range` relativo no `opening_range`;
   `adx_trend` M5 (ex.: `adx_period` 20, `adx_min` 30, `atr_mult` 2) em dry-run/demo
   para comparar o ao vivo com o backtest.
3. Ler o CSV no formato exportado pelo Profit.
4. Gerar o código NTSL da estratégia escolhida e conferir o backtest do Profit contra o do Python.
5. Atualizar o README (MT5 passa a ser opcional).

## Do lado do usuário
- Confirmar na página de custos o mínimo de minicontratos para isenção do MT5 (1 ou 5).
- Criar a chave da API da Anthropic e gravá-la em `ANTHROPIC_API_KEY` (ver README).
- Instalar o Google Drive para desktop e pôr a pasta em `stock_picking.backup_dir` no
  `config/config.yaml`.
