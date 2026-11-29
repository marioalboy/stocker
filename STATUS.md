# Status do projeto (29/11/2026)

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

## Decisão pendente
- **A.** Ficar na Rico: robô em NTSL no ProfitPRO; Python para pesquisar e validar
  estratégias (recomendado para começar).
- **B.** Abrir conta numa corretora com MT5 e executar direto pelo Python.

## Próximos passos (caminho A)
1. Implementar as estratégias candidatas:
   - rompimento da faixa de abertura (WIN, 5 min);
   - volta à média com Bollinger/VWAP (WIN, 5 min);
   - tendência com ADX e stop por ATR (WIN e ações, 15 min);
   - IFR(2) com compra em quedas (ações, diário; precisa permitir posição de um dia para o outro).
2. Otimização de parâmetros com validação fora da amostra e tabela comparativa.
3. Ler o CSV no formato exportado pelo Profit.
4. Gerar o código NTSL da estratégia escolhida e conferir o backtest do Profit contra o do Python.
5. Atualizar o README (MT5 passa a ser opcional).

## Do lado do usuário
- Decidir entre A e B.
- Exportar do Profit o histórico do WIN (5 min) e das ações escolhidas em CSV.
