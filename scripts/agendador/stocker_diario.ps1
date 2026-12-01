<#
Executado pelo Agendador de Tarefas do Windows (tarefa "Stocker picking", dias úteis às
09:00, sem depender de sessão aberta). Abre o MT5 e roda em paralelo os dois robôs na
mesma conta: ações (stock picking, até a zeragem e o relatório do dia) e mini-índice
(`stocker run`, até a zeragem com a posição zerada); 18:00 no máximo. Depois fecha o MT5.

Se um robô cair (MT5 ainda carregando, queda de conexão), ele é reiniciado em 1 minuto;
o de ações retoma o dia pelo diário (SQLite). Log em logs\agendador-AAAA-MM-DD.log.
#>
param(
    [string]$Terminal = "C:\Program Files\Clear Investimentos MT5 Terminal\terminal64.exe",
    [int]$EsperaMt5 = 60,          # segundos para o MT5 abrir e conectar
    [string]$Limite = "17:30"      # não reinicia o robô depois disso
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $root
New-Item -ItemType Directory -Force (Join-Path $root "logs") | Out-Null
$hoje = Get-Date -Format "yyyy-MM-dd"
$log = Join-Path $root "logs\agendador-$hoje.log"

function Write-Log([string]$msg) {
    ("{0:HH:mm:ss} {1}" -f (Get-Date), $msg) | Out-File -FilePath $log -Append -Encoding utf8
}

# Sem sessão aberta, as variáveis de usuário podem não vir no ambiente: lê do registro.
foreach ($name in "ANTHROPIC_API_KEY", "STOCKER_MT5_PASSWORD") {
    if (-not [Environment]::GetEnvironmentVariable($name, "Process")) {
        $v = [Environment]::GetEnvironmentVariable($name, "User")
        if ($v) { [Environment]::SetEnvironmentVariable($name, $v, "Process") }
    }
}
$env:PYTHONIOENCODING = "utf-8"
$sessao = (Get-Process -Id $PID).SessionId
Write-Log ("início; sessão do Windows {0}; chave da API {1}" -f $sessao,
    $(if ($env:ANTHROPIC_API_KEY) { "ok" } else { "AUSENTE (notícias ficarão indefinidas)" }))

$mt5 = $null
try {
    $aberto = Get-Process terminal64 -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $Terminal }
    if ($aberto) {
        Write-Log ("MT5 já estava aberto (pid {0}, sessão {1})" -f $aberto[0].Id, $aberto[0].SessionId)
        if ($aberto[0].SessionId -ne $sessao) {
            Write-Log "aviso: o MT5 aberto está em outra sessão; o robô pode não conseguir conectar"
        }
    } else {
        $mt5 = Start-Process -FilePath $Terminal -PassThru
        Write-Log ("MT5 iniciado (pid {0}); aguardando {1}s" -f $mt5.Id, $EsperaMt5)
        Start-Sleep -Seconds $EsperaMt5
    }

    $py = Join-Path $root ".venv\Scripts\python.exe"
    $limiteHora = [datetime]::ParseExact($Limite, "HH:mm", $null)
    # Os dois robôs em paralelo, na mesma conta: ações (picking) e mini-índice (run).
    $robos = @(
        @{ Nome = "picking"; Args = @("-m", "stocker", "picking", "--sair-no-fim") },
        @{ Nome = "win"; Args = @("-m", "stocker", "run", "--sair-no-fim") }
    )
    foreach ($r in $robos) { $r.Tentativa = 0; $r.Proc = $null; $r.Fim = $false; $r.Proxima = Get-Date }

    function Start-Robo($r) {
        $r.Tentativa++
        $n = $r.Tentativa
        $out = Join-Path $root ("logs\{0}-{1}-{2}.out.log" -f $r.Nome, $hoje, $n)
        $err = Join-Path $root ("logs\{0}-{1}-{2}.err.log" -f $r.Nome, $hoje, $n)
        $r.Proc = Start-Process -FilePath $py -ArgumentList $r.Args -WorkingDirectory $root `
            -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError $err
        $null = $r.Proc.Handle  # guarda o handle para ler o código de saída depois
        Write-Log ("{0}: tentativa {1} (pid {2})" -f $r.Nome, $n, $r.Proc.Id)
    }

    while (($robos | Where-Object { -not $_.Fim }).Count -gt 0) {
        foreach ($r in $robos) {
            if ($r.Fim) { continue }
            if ($null -eq $r.Proc) {
                if ((Get-Date) -ge $r.Proxima) { Start-Robo $r }
                continue
            }
            if (-not $r.Proc.HasExited) { continue }
            $codigo = $r.Proc.ExitCode
            Write-Log ("{0} terminou com código {1}" -f $r.Nome, $codigo)
            $r.Proc = $null
            if ($codigo -eq 0) {
                $r.Fim = $true
            } elseif ((Get-Date) -ge $limiteHora) {
                Write-Log ("{0}: passou de {1}; não reinicia" -f $r.Nome, $Limite)
                $r.Fim = $true
            } else {
                $r.Proxima = (Get-Date).AddSeconds(60)
            }
        }
        Start-Sleep -Seconds 5
    }
} catch {
    Write-Log ("erro: {0}" -f $_)
    throw
} finally {
    $abertos = Get-Process terminal64 -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $Terminal -and $_.SessionId -eq $sessao }
    foreach ($t in $abertos) {
        $null = $t.CloseMainWindow()
        if (-not $t.WaitForExit(20000)) { Stop-Process -Id $t.Id -Force }
        Write-Log ("MT5 fechado (pid {0})" -f $t.Id)
    }
    Write-Log "fim"
}
