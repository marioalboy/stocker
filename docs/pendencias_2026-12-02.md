# Pendências de 02/12/2026 (análise do pregão)

Tarefas para o Claude rodando no Windows, em `C:\projetos\stocker`. Fazer na ordem.

## Situação em 02/12, à noite

- **1. Feito.** `.venv` recriado; 114 testes passam e o `stocker check` conecta na demo.
  Problema extra: o pip instalou o pandas 3.1.2 e o Smart App Control do Windows bloqueou as
  DLLs dele ("Uma política de Controle de Aplicativo bloqueou este arquivo"). Com o pandas
  3.0.6 funciona; o `pyproject.toml` agora pede `pandas<3.1`.
- **2. Corrigido.** Novo método `recent_bars` no broker (a partir da posição 0), usado só no
  `_load_context`; `closed_bars` não mudou. Teste
  `test_context_before_the_open_uses_yesterdays_close`, com um broker falso que pula a
  última barra como o MT5. Reprocessamento com o próprio robô em dry-run (M5 e D1 do MT5,
  classificações gravadas do dia, entrada na abertura da barra seguinte, sem custos):
  - 01/12: compras RAIL3 (10:45, -R$ 42, stop) e RDOR3 (11:40, -R$ 63, stop); EMBJ3 chegou a
    8 pontos às 10:25, mas 1 lote (R$ 10.740) não cabia. Total: -R$ 105.
  - 02/12: compras CSMG3 (10:25, +R$ 108), ENEV3 (10:25, -R$ 23, stop) e RAIL3 (11:55,
    +R$ 38). VIVT3 (+54) e TIMS3 (-66) ficaram sem capital. Total: +R$ 123.
  - Com o contexto certo, a eliminação por MM50 continua em 75-77%, e a nota máxima foi 8.
- **3. Sem bug, mas a média é distorcida.** A fonte de volume é a mesma (`real_volume`,
  nenhuma ação cai no `tick_volume`) e o histórico cobre 22-23 pregões. O ponto é raro: só
  4-10% das ações passaram de 1,5x em 30/11-02/12. Achado: a média de 20 pregões é puxada
  por dias atípicos (13/11, 27/11, 03/11). Para a ação típica, a média fica 1,43x acima da
  mediana; na RAIL3 fica 19x (11/11 teve 31,5 milhões na faixa, 239x a mediana). Na prática,
  "1,5x a média" vira cerca de 2,1x o volume normal. **Decidido:** passa a ser 1,5x a
  MEDIANA dos 20 pregões, a partir de 03/12. Se a mediana não performar bem, testar a
  média aparada (STATUS.md).
- **4.** No Windows o `git status` não mostra o ruído de CRLF (o `core.autocrlf` normaliza).
  Nada feito.

## 1. URGENTE: recriar o `.venv` do Windows

Em 02/12, um `uv run` executado pelo WSL apagou o `.venv` do Windows e deixou no lugar um
venv de Linux (com `bin/` e `lib/`, sem `Scripts\`). O agendador
(`scripts/agendador/stocker_diario.ps1`, linha 53) usa `.venv\Scripts\python.exe`. Sem ele,
os robôs não iniciam às 09:00.

```powershell
Remove-Item -Recurse -Force .venv
py -3.13 -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m stocker check   # conexão com a demo da Clear
```

Confira que `.venv\Scripts\python.exe` existe e que `import MetaTrader5` funciona.

## 2. Bug: o contexto diário do picking usa o fechamento de ANTEONTEM

**Sintoma (02/12):** o ponto `gap` não foi dado em nenhuma das 283 avaliações, embora as
candidatas tenham aberto com gap de -0,8% a +0,5% (a faixa que pontua vai de -1% a +3%).
Com o fechamento certo, 6 ações (CSMG3, VIVT3, TAEE11, ABEV3, TIMS3, RAIL3) passariam de 7
para 8 pontos e haveria compras. A simulação deu cerca de +R$ 160 antes dos custos (CSMG3
+108, VIVT3 +54).

**Causa:** `MT5Broker.closed_bars` (`src/stocker/broker/mt5.py:130`) chama
`copy_rates_from_pos(symbol, tf, 1, count)`, ou seja, sempre pula a barra mais recente,
supondo que ela ainda esteja em formação. `PickingEngine._load_context`
(`src/stocker/picking/engine.py:87-96`) roda às 09:02, ANTES do pregão de ações. Nessa hora
ainda não há barra D1 de hoje, então a barra pulada é a de ontem, que já está fechada.
Resultado: o contexto fica atrasado em um dia.

- `prev_close` vira o fechamento de anteontem e o `gap` sai errado. Em 02/12 foi comparado
  com 30/11; como 01/12 caiu cerca de 2%, todos os gaps ficaram abaixo de -1%.
- O filtro de tendência (MM50 e MM50 de 10 pregões antes), o `ret60` (força relativa), a
  resistência de 120 pregões e o retorno de 60 pregões do BOVA11 também ficam atrasados em
  um dia.
- O histórico M5 (`HISTORY_M5`) perde a última barra de ontem. O efeito é pequeno, porque
  só a faixa 10:00-10:15 é usada.

O `_today` (linha 288), chamado durante o pregão, NÃO tem o problema: lá a barra em
formação existe de fato.

**Correção sugerida:** no `_load_context`, buscar as barras incluindo a posição 0 e
descartar só as barras com data >= hoje. O filtro `index.normalize() < day` já existe em
`daily_context` e no cálculo do BOVA11. Opções:
- um parâmetro em `closed_bars` (ex.: `include_last: bool = False`) ou um método novo no
  broker (`bars(symbol, tf, count)` a partir da posição 0), implementado também em
  `tests/fakes.py`;
- não mudar o comportamento padrão de `closed_bars`, que o robô do WIN
  (`src/stocker/engine.py:154`), o `export` e o `diagnostics` usam durante o pregão.

**Teste a criar** (`tests/test_picking.py`): broker falso cujas barras D1 terminam ontem
(sem barra de hoje, como às 09:02) e que respeita a semântica "pula a última". O teste
verifica que `contexts[t].prev_close` é o fechamento de ontem e que o `gap` pontua quando a
abertura fica entre -1% e +3% desse fechamento. Hoje o fake provavelmente não pula a
última barra, e é por isso que os testes não pegaram o bug. Confirme em `tests/fakes.py`.

**Depois de corrigir:** reprocessar 01/12 e 02/12 com as barras gravadas em
`diario/stocker.db` (tabela `barras`) e ver quais compras teriam saído.

## 3. Verificar: o ponto `volume` nunca foi dado

O ponto `volume` ficou zerado em todas as avaliações de 01/12 e 02/12. O volume da faixa
10:00-10:15 nesses dias foi parecido com o dos anteriores (ex.: TAEE11 22.900 / 43.500 /
53.000 em 30/11, 01/12, 02/12), então pode ser só que a exigência de 1,5x a média de 20
pregões é alta. Conferir:
- se `daily_context` calcula `or_volume_avg` com a mesma fonte de volume da faixa de hoje
  (`real_volume` ou `tick_volume`, em `mt5.py:135`);
- se o histórico de 2.500 barras M5 cobre mesmo cerca de 20 pregões das 10:00-10:15 de cada
  ação;
- logar `orr.volume / or_volume_avg` de algumas ações para ver a distribuição.

## 3b. Acompanhar: notícia negativa elimina a ação (assimetria)

Em 02/12 a EMBJ3 foi classificada como negativa/media e eliminada o dia todo, por causa
desta reportagem: "Embraer diz que foi pega de surpresa com possibilidade de tarifas dos
EUA e 'conta com bom-senso'" (Estadão, 01/12 17:54, depois do fechamento). Mesmo assim, foi
a maior alta do universo: +4,15% (gap +0,5%, +2,9% até 12:00).

Em `rules.evaluate`, a notícia negativa ELIMINA a ação, e a positiva só soma 1 (media) ou
2 (alta) pontos. Um erro de classificação negativa custa a ação inteira no dia.

Por enquanto é um caso só; não mudar nada ainda. A ideia é juntar dados:
- a cada dia, comparar o resultado do dia das ações com notícia negativa com o das demais
  (`classificacoes` x `barras`; dá para adaptar `scripts/analise_altas_picking.py`);
- se as negativas não caírem mais que as outras com frequência, testar a notícia negativa
  como pontos a menos (ex.: -2 para media, eliminar só para alta), em vez de eliminação
  para qualquer relevância.

**O que de fato moveu a EMBJ3** (informação trazida pelo usuário, não confirmada em fonte
aberta): o BB Investimentos incluiu EMBJ3 e CURY3 na Carteira 5+ de dezembro (divulgada em
30/11, vale desde 01/12), no lugar de VALE3 e CXSE3. O banco mantém recomendação de compra,
com preço-alvo de R$ 123 para o fim de 2027. Genial e BTG também colocaram a Embraer nas
carteiras de dezembro. Já a tarifa dos EUA (10% sobre aviões prontos) foi proposta em 25/11:
a ação caiu até 9,6% naquele dia e se recuperou nos seguintes. A decisão dos EUA só sai depois
da audiência de 14/01. A reportagem do Estadão de 01/12 era só a reação da empresa a isso, mas
o Claude a tratou como fato novo.

Dois problemas, a avaliar com dados (não mudar sem medir):
- **Janela de notícias curta:** `news.py` busca só desde as 17:00 do dia anterior, e o
  Claude não sabe o que já é conhecido. Proposta: mandar na consulta de cada ação também as
  manchetes dos últimos 5 a 7 dias, como "contexto já conhecido, provavelmente no preço",
  separadas das notícias novas. Atenção ao custo em tokens: hoje são cerca de 88 mil tokens
  por dia, em 55 chamadas.
- **Carteiras recomendadas do mês:** pelas regras (`rules.py`, item 1), recomendação de
  analista não conta como notícia positiva. Na virada do mês, porém, entrar em carteiras
  recomendadas (BB-BI, BTG, Genial, XP, Itaú BBA…) parece trazer compras nos primeiros
  pregões. Proposta: gravar no diário as entradas e saídas dessas carteiras em cada mês e
  medir o retorno das ações incluídas nos primeiros 1 a 5 pregões, contra o BOVA11. Só se
  houver vantagem consistente vale transformar isso em pontos (ex.: +1 nos primeiros dias
  do mês).

## 4. Quebras de linha (não comitar)

Pelo WSL, 34 arquivos aparecem modificados (`STATUS.md`, `docs/`, `config.py`,
`tests/test_backtest.py`), mas a diferença é só CRLF x LF: `git diff --ignore-cr-at-eol`
fica vazio. Não comitar essa conversão. Se quiser eliminar o ruído, criar um
`.gitattributes` com `* text=auto` (e `*.ps1 text eol=crlf`, se o PowerShell precisar) e
rodar `git add --renormalize .`.

## 5. Contexto do dia, para referência

- Robô do WIN (`adx_trend` M5, só comprado, até 12:00): nenhuma operação. Só houve ADX >= 30
  com -DI > +DI (queda), e o índice caiu de cerca de 175.200 para 173.500.
- Picking: nenhum sinal. Nota máxima 7; eliminações: 73% por MM50, 19% por "na faixa ou
  abaixo".
- As três com notícia positiva (GGBR4, GOAU4, SUZB3) nunca passaram da faixa de abertura e
  caíram no dia. EMBJ3, com notícia negativa, foi a maior alta (+4,15%).
- As 10 maiores altas do universo e o motivo de cada eliminação estão na conversa de
  02/12. O script da análise cruza a tabela `barras` com `avaliacoes`.
