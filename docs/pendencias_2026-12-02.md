# Pendências de 02/12/2026 (análise do pregão)

Tarefas para o Claude rodando no Windows, em `C:\projetos\stocker`. Fazer na ordem.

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
