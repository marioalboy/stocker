# Stocker

Robô de operações automatizadas na B3 via **MetaTrader 5**, pensado para conta na Clear.
Opera mini-índice (WIN) e ações à vista.

> ⚠️ Operar com robô envolve risco real de perda. As estratégias incluídas são
> **candidatas ainda não validadas**: rode backtests antes de usar qualquer uma.
> O robô vem **travado para conta demo**.

## Como funciona

```
MT5 (terminal da Clear) ⇄ broker/mt5.py ⇄ engine.py ⇄ strategy/  (sinal)
                                             └──── risk.py     (limites)
```

- **Estratégia** (`src/stocker/strategy/`): olha as barras fechadas e devolve a posição
  desejada (+1 comprado, -1 vendido, 0 zerado).
- **Risco** (`risk.py`): janela de horário para entradas, zeragem no fim do dia (só dos
  ativos com `day_trade: true`), perda máxima diária e número máximo de operações por
  dia. Vale acima da estratégia.
- **Motor** (`engine.py`): a cada barra nova, compara a posição desejada com a atual e
  envia a ordem a mercado com stop e alvo.
- **Backtest** (`backtest.py`): executa o sinal na abertura da barra seguinte, checa
  stop/alvo pela máxima/mínima (stop primeiro), desconta custos e, nos ativos de day
  trade, aplica a mesma janela de entradas e a mesma zeragem do robô ao vivo.
- **Contratos** (`contracts.py`): `WIN$AUTO` vira o contrato vigente (ex.: `WINZ26`),
  com rolagem 2 dias antes do vencimento.

## Estratégias

Todas decidem no fechamento da barra; as saídas (stop móvel, volta à média, alvo) fazem
parte do sinal. O `stop_distance` do config é um stop de proteção extra, enviado com a
ordem para a corretora.

| Nome | Ideia | Para | Principais parâmetros |
|---|---|---|---|
| `opening_range` | Rompimento da faixa dos primeiros minutos; uma entrada por dia, stop no lado oposto (ou no meio) da faixa, alvo opcional em múltiplos da faixa | WIN, M5 | `range_minutes`, `entry_until`, `stop`, `target_mult`, `max_range` |
| `bollinger_vwap` | Compra abaixo da banda inferior **e** da VWAP do dia (venda no espelho); sai na média, no stop por ATR ou por tempo | WIN, M5 | `period`, `width`, `use_vwap`, `exit_at`, `stop_atr`, `max_bars`, `skip_first_bars` |
| `adx_trend` | Com ADX acima do mínimo, entra no cruzamento dos DIs; stop móvel por ATR que nunca recua; sinal contrário vira a mão | WIN e ações, M15 | `adx_period`, `adx_min`, `atr_mult`, `intraday` |
| `rsi2` | IFR(2) abaixo do nível com preço acima da média de 200; sai acima da máxima dos 2 dias anteriores ou por tempo. Só compra | Ações, D1, `day_trade: false` | `entry_level`, `exit_highs`, `trend_period`, `max_bars` |
| `ma_cross` | Exemplo didático de cruzamento de médias | — | `fast`, `slow` |

Os indicadores (médias, ATR, ADX, IFR, Bollinger, VWAP do dia) ficam em `indicators.py`
e usam a suavização de Wilder, como o MT5.

## Travas de segurança

1. `dry_run: true` (padrão): lê dados reais do MT5 e só **registra** as ordens.
2. Conta real é recusada, na conexão e em cada ordem, a menos que existam
   **as duas coisas**: `allow_live: true` no config e a variável de ambiente
   `STOCKER_LIVE_CONFIRM=EU_ACEITO_O_RISCO`.
3. A senha do MT5 nunca vai para arquivo: use `STOCKER_MT5_PASSWORD` ou deixe o terminal logado.

## Pré-requisitos (Windows)

A biblioteca `MetaTrader5` só funciona com o **Python do Windows**, na mesma máquina
do terminal. O Python do WSL serve para desenvolver e rodar os testes, não para operar.

1. Instale o **MetaTrader 5 da Clear** e abra uma **conta demo** (na Clear, a demo
   custa R$ 9,90/mês; ver `docs/custos_clear.md`).
2. No MT5: *Ferramentas → Opções → Expert Advisors*, marque "Permitir negociação
   algorítmica" e ligue o botão **Algo Trading** na barra.
3. Instale o Python para Windows em [python.org](https://www.python.org/downloads/windows/)
   (confira no PyPI qual versão o pacote `MetaTrader5` suporta).

## Instalação e uso

No PowerShell, numa cópia do repositório no disco do Windows (ex.: `C:\projetos\stocker`):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy config\config.example.yaml config\config.yaml   # edite login/servidor da demo
stocker run            # dry-run: só registra as ordens em logs/stocker.log
```

Antes de rodar o robô, teste a conexão:

```powershell
stocker check                 # terminal, conta, contrato do WIN, cotação, histórico
stocker check --order-test    # na DEMO: compra 1 WIN a mercado e zera em seguida
```

O `--order-test` só funciona em conta demo, sem posição aberta no ativo e após
confirmação.

Para enviar ordens na **demo**, coloque `dry_run: false` no `config/config.yaml`.

Para ver as posições abertas na conta, sem enviar nenhuma ordem:

```powershell
stocker posicoes                      # todas: entrada, cotação atual, stop, alvo e resultado
stocker posicoes --symbol PETR4       # só este ativo (pode repetir)
```

A coluna "até stop" é quanto o preço ainda pode andar contra a posição até o stop, em % da
cotação atual; o resultado em R$ é o que o MT5 calcula. Avisa posição sem stop na
corretora e cotação que já passou do stop.

Para zerar posições abertas a mercado (pare o robô antes, senão ele pode reabrir a
posição na próxima barra):

```powershell
stocker flatten                      # lista todas as posições da conta e pede confirmação
stocker flatten --symbol 'WIN$AUTO'  # só o contrato vigente do WIN
stocker flatten --yes                # sem confirmação
```

Ele confere cada ativo depois da ordem e avisa se algum não zerou. A trava de conta real
vale aqui também.

Para gerar os dados do backtest, exporte o histórico do MT5 para CSV
(`time,open,high,low,close,volume`):

```powershell
stocker export 'WIN$' M5 dados\win_m5.csv     # série contínua do mini índice
stocker export PETR4 D1 dados\petr4_d1.csv
stocker export 'WIN$' M5 dados\win_2025.csv --start 2025-01-01 --end 2025-12-31
```

Sem `--bars`/`--start`, vem tudo o que o terminal fornece, até o limite de "Máx. barras
no gráfico" (*Ferramentas → Opções → Gráficos*). Na primeira vez o terminal baixa o
histórico do servidor e pode levar alguns minutos. No PowerShell, ponha entre **aspas
simples** os símbolos com `$` (`'WIN$AUTO'`); sem elas, o `$AUTO` vira variável vazia.

Backtest a partir do CSV:

```powershell
stocker backtest 'WIN$AUTO' dados\win_m5.csv --cost 1.5   # R$ por contrato por lado
stocker backtest PETR4 dados\petr4_d1.csv --cost 0.01
```

Otimização de parâmetros com validação **walk-forward** (escolhe a melhor combinação da
grade em 12 meses, mede nos 3 meses seguintes e anda a janela; só o resultado dessas
janelas de teste vale como estimativa):

```powershell
stocker optimize 'WIN$AUTO' dados\win_m5.csv --strategy opening_range --cost 1.5 --out docs\otimizacao\opening_range_m5.md
stocker optimize 'WIN$AUTO' dados\win_m5.csv --strategy adx_trend --timeframe M15 --cost 1.5
```

As grades ficam em `optimize.py` (`DEFAULT_GRIDS`); `--timeframe` agrupa as barras do CSV
(ex.: M15 a partir de M5); `--train`/`--test` mudam as janelas, em meses; `--long-only`
testa só compras. No `optimize` e no `backtest`, `--entry-end HH:MM` e `--flatten-at HH:MM`
simulam outro horário de operação sem mexer no config (ex.: só de manhã:
`--entry-end 12:00 --flatten-at 12:30`). Só vale para
ativos com `day_trade: true`. O relatório compara o walk-forward com os parâmetros
fixos do config e lista as melhores combinações no histórico inteiro (essas são
otimistas: foram escolhidas olhando os mesmos dados).

O primeiro argumento é o `symbol` como está no config (é de lá que vêm a estratégia e
os parâmetros). Na Clear não há corretagem: o custo é emolumento da B3 + slippage.

### Stock picking por notícias (`stocker picking`)

Day trade de ações do Ibovespa, só compra, avaliado direto na demo (sem backtest: não há
como reproduzir as notícias do passado). As regras são fixas e estão em
`src/stocker/picking/rules.py`:

0. Universo: a carteira do dia do Ibovespa, lida do site da B3 (uma ação por empresa:
   PETR4 e não PETR3, a de maior peso). Se a B3 falhar, usa a última carteira salva.
1. Às 09:40, busca as notícias de cada ação desde o fechamento anterior (Google Notícias
   e fatos relevantes / comunicados da CVM) e o Claude classifica cada uma em positiva,
   negativa ou neutra, com relevância alta, media ou baixa (proventos, OPA e
   recomendações de analistas não contam como notícia boa).
2. Faixa de abertura: 10:00–10:15. A partir das 10:30, a cada barra M5 até 12:00, todas
   as ações são avaliadas. Eliminadas: fora da tendência (fechamento anterior abaixo da
   MM50 diária, ou MM50 caindo), notícia negativa, preço ainda na faixa, stop (mínima da
   faixa) a mais de 3%.
3. Pontuação (máx. 11): força relativa de 60 pregões contra o BOVA11 3; espaço até a
   máxima de 120 pregões ≥ 2x o risco 1; volume da faixa ≥ 1,5x o usual 1; acima da VWAP
   1; acima da abertura 1; gap entre -1% e +3% 1; no terço de cima do dia 1; notícia
   positiva media 1 / alta 2. Compra as de pontuação ≥ `min_score` (8), da maior para a
   menor; nenhuma chegou lá, não compra.
4. Lotes de 100 até R$ 5 mil por ação (1 lote se passa disso e couber: o MT5 da Clear
   não tem o fracionário); abertas somando no máximo R$ 10 mil (a que sai no stop libera
   o capital); risco até o stop ≤ 2% do total por operação; zera às 16:30; para no dia
   se a conta perder R$ 300. As candidatas sem capital são registradas, com o resultado
   simulado.

Os pesos não foram calibrados: a tabela `avaliacoes` do diário grava a pontuação de todas
as ações a cada barra, para calibrar com os dados da demo.

O Claude precisa da chave da API da Anthropic na variável de ambiente `ANTHROPIC_API_KEY`
(nunca em arquivo). Para gravá-la no Windows sem que ela apareça no histórico do
PowerShell:

```powershell
[Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY", (Read-Host "chave"), "User")
# feche e abra o PowerShell, depois:
stocker noticias PETR4 ITUB4     # busca e classifica agora, sem MT5 e sem ordens
stocker noticias --no-ai         # só lista as manchetes
stocker picking                  # o robô (usa dry_run do config: false = ordens na demo)
```

O diário fica num banco SQLite, `diario/stocker.db`, com as tabelas `universo`,
`noticias` (cada notícia: fonte, horário, título, link), `classificacoes` (o que o Claude
recebeu e respondeu, com tokens), `avaliacoes` (pontuação de cada ação a cada barra),
`sinais` (cada candidata acima do mínimo, comprada ou não e por quê),
`resultados` (real e simulado de cada sinal, gravados após a zeragem) e `barras` (M5 do
dia de todo o universo, para testar outras regras depois). Reiniciar o robô no meio do
dia não repete sinais nem chama a API de novo.

```powershell
stocker diario exportar               # um CSV por tabela em diario\export (abre no Excel)
stocker diario backup --to "G:\Meu Drive\stocker"
```

Com `backup_dir` no config, o robô copia o banco para essa pasta no fim de cada dia; com
o [Google Drive para desktop](https://www.google.com/drive/download/) instalado, use uma
pasta dele (ex.: `G:\Meu Drive\stocker`) e o app sobe a cópia para a nuvem. No pandas:
`pd.read_sql_query("SELECT * FROM sinais", sqlite3.connect("diario/stocker.db"))`.
Parâmetros na seção `stock_picking` do `config.example.yaml`.

## Desenvolvimento (WSL/Linux)

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e '.[dev]'
.venv/bin/pytest
```

Para criar uma estratégia, herde de `Strategy`, implemente `target_series` (posição
desejada em cada barra) e `target_position` (a da última barra), defina `warmup` e
registre em `strategy/__init__.py` (`REGISTRY`).

## Limitações conhecidas

- Vencimentos do WIN deslocados por feriado não são tratados.
- O backtest não simula slippage além do custo fixo nem leilão de abertura, e não aplica
  a perda máxima diária nem o limite de operações por dia.
- As estratégias com estado (stop móvel, uma entrada por dia) recalculam o estado a
  partir das barras que o robô busca (3x o `warmup`). Nas de day trade isso cobre o
  pregão; numa posição de swing muito longa o estado ao vivo pode diferir do backtest.
- Assume conta **netting** (padrão da B3); conta hedging é recusada.
- O horário das barras é o do servidor do MT5.
