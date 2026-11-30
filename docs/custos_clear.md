# Custos da Clear Corretora (levantamento de 30/11/2026)

A página oficial (<https://corretora.clear.com.br/custos/>) bloqueia leitura automatizada
(HTTP 403). Os dados abaixo vêm de trechos das páginas da própria Clear indexados em busca
e de sites de comparação. **Conferir na página oficial e na primeira nota de corretagem.**

## Custos da corretora

| Item | Valor | Fonte |
|---|---|---|
| Corretagem (ações, mini índice, mini dólar, todos os produtos) | R$ 0 | Clear (custos / day trade) |
| Custódia | R$ 0 | Clear (custos) |
| Abertura e manutenção de conta | R$ 0 | Clear (custos) |
| MetaTrader 5 – conta real | Grátis com volume mínimo de minicontratos (WIN/WDO/BIT) **com RLP ativo** no mês; senão cobra o preço do plano | Clear (MT5 / day trade) |
| MetaTrader 5 – conta demo | **R$ 9,90/mês** | Clear (plataformas) |
| Zeragem compulsória (WIN/WDO em day trade) | R$ 12,50 por contrato | site de terceiros, informação antiga |

**Divergência:** uma página da Clear fala em **5 minicontratos/mês** com RLP para a isenção
da plataforma; outra fala em **1 minicontrato/mês**. Confirmar qual vale para o MT5.

**RLP (Retail Liquidity Provider):** ao ativar, a corretora pode ser a contraparte das
ordens. É exigido para a isenção. Para o robô, o efeito a observar é a qualidade de
execução (preço e velocidade do preenchimento) comparada ao livro.

## Custos da B3 (não são da corretora)

Emolumentos e taxa de registro são cobrados por contrato, a cada execução. Valores citados
em comparativos para day trade: cerca de **R$ 0,25 a R$ 0,46 por contrato de WIN** e cerca
de **R$ 1,20 por contrato de WDO**. A tabela da B3 muda conforme faixa de volume; usar o
valor da nota de corretagem real.

## Impostos (regra geral, não é da Clear)

- Day trade: 20% sobre o lucro líquido do mês, via DARF até o último dia útil do mês
  seguinte; IRRF ("dedo-duro") de 1% sobre o resultado positivo de cada dia.
- Prejuízo de day trade só compensa lucro de day trade.

## Implicações para o projeto

1. **Trava de conta demo:** o robô só opera em conta demo hoje, e a demo do MT5 na Clear
   custa R$ 9,90/mês. Contar com esse custo na fase de testes.
2. **Custo no backtest (`--cost`, R$ por contrato por lado):** sem corretagem, o custo é
   emolumento + slippage. Para o WIN, 1 tick (5 pontos × R$ 0,20) = R$ 1,00 de slippage;
   ponto de partida sugerido: `--cost 1.5` por contrato por lado. Ajustar quando houver
   notas reais.
3. **Isenção do MT5:** a estratégia precisa negociar o mínimo de minicontratos no mês com
   RLP ativo, ou a mensalidade entra na conta do resultado.
4. **Zeragem compulsória:** o robô deve zerar as posições de day trade antes do horário de
   corte da Clear, para não pagar a taxa de zeragem.
