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

## Próximos passos
(A lista abaixo foi escrita para o caminho A; os itens 3 e 4, de Profit/NTSL, deixam de
valer, e os dados históricos passam a vir do próprio MT5.)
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
- Concluir a abertura da conta na Clear e instalar o MT5 (conta demo para testes).
- Confirmar na página de custos o mínimo de minicontratos para isenção do MT5 (1 ou 5).
