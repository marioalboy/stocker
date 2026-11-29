# Stocker

Robô de operações automatizadas na B3 via **MetaTrader 5**, pensado para conta na Rico.
Opera mini-índice (WIN) e ações à vista.

> ⚠️ Operar com robô envolve risco real de perda. A estratégia incluída (`ma_cross`)
> é só um **exemplo para testar a infraestrutura**, não uma estratégia validada.
> O robô vem **travado para conta demo**.

## Como funciona

```
MT5 (terminal da Rico) ⇄ broker/mt5.py ⇄ engine.py ⇄ strategy/  (sinal)
                                             └──── risk.py     (limites)
```

- **Estratégia** (`src/stocker/strategy/`): olha as barras fechadas e devolve a posição
  desejada (+1 comprado, -1 vendido, 0 zerado).
- **Risco** (`risk.py`): janela de horário para entradas, zeragem no fim do dia, perda
  máxima diária e número máximo de operações por dia. Vale acima da estratégia.
- **Motor** (`engine.py`): a cada barra nova, compara a posição desejada com a atual e
  envia a ordem a mercado com stop e alvo.
- **Backtest** (`backtest.py`): executa o sinal na abertura da barra seguinte, checa
  stop/alvo pela máxima/mínima (stop primeiro) e desconta custos.
- **Contratos** (`contracts.py`): `WIN$AUTO` vira o contrato vigente (ex.: `WINZ26`),
  com rolagem 2 dias antes do vencimento.

## Travas de segurança

1. `dry_run: true` (padrão): lê dados reais do MT5 e só **registra** as ordens.
2. Conta real é recusada, na conexão e em cada ordem, a menos que existam
   **as duas coisas**: `allow_live: true` no config e a variável de ambiente
   `STOCKER_LIVE_CONFIRM=EU_ACEITO_O_RISCO`.
3. A senha do MT5 nunca vai para arquivo: use `STOCKER_MT5_PASSWORD` ou deixe o terminal logado.

## Pré-requisitos (Windows)

A biblioteca `MetaTrader5` só funciona com o **Python do Windows**, na mesma máquina
do terminal. O Python do WSL serve para desenvolver e rodar os testes, não para operar.

1. Instale o **MetaTrader 5 da Rico** e abra uma **conta demo** pelo próprio terminal.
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

Para enviar ordens na **demo**, coloque `dry_run: false` no `config/config.yaml`.

Backtest a partir de um CSV (`time,open,high,low,close,volume`):

```bash
stocker backtest PETR4 dados/petr4_m15.csv --cost 0.01
```

## Desenvolvimento (WSL/Linux)

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e '.[dev]'
.venv/bin/pytest
```

Para criar uma estratégia, herde de `Strategy`, implemente `target_position` e registre
em `strategy/__init__.py` (`REGISTRY`).

## Limitações conhecidas

- Vencimentos do WIN deslocados por feriado não são tratados.
- O backtest não simula slippage além do custo fixo nem leilão de abertura.
- Assume conta **netting** (padrão da B3); conta hedging é recusada.
- O horário das barras é o do servidor do MT5.
