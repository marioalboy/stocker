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

## Próximos passos
(A lista abaixo foi escrita para o caminho A; os itens 3 e 4, de Profit/NTSL, deixam de
valer, e os dados históricos passam a vir do próprio MT5.)
1. ~~Implementar as estratégias candidatas~~ (feito em 30/11/2026: `opening_range`,
   `bollinger_vwap`, `adx_trend`, `rsi2`; backtest com zeragem e janela de entradas;
   opção `day_trade: false` para o IFR(2) dormir posicionado).
2. Otimização de parâmetros com validação fora da amostra e tabela comparativa.
3. Ler o CSV no formato exportado pelo Profit.
4. Gerar o código NTSL da estratégia escolhida e conferir o backtest do Profit contra o do Python.
5. Atualizar o README (MT5 passa a ser opcional).

## Do lado do usuário
- Confirmar na página de custos o mínimo de minicontratos para isenção do MT5 (1 ou 5).
