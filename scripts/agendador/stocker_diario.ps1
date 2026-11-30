<#
Executado pelo Agendador de Tarefas do Windows (tarefa "Stocker picking", dias úteis às
09:00, sem depender de sessão aberta). Abre o MT5, roda o robô de stock picking até a
zeragem e o relatório do dia (ou 18:00) e fecha o MT5.

Se o robô cair (MT5 ainda carregando, queda de conexão), ele é reiniciado em 1 minuto;
o robô retoma o dia pelo diário (SQLite). Log em logs\agendador-AAAA-MM-DD.log.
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
    $tentativa = 0
    while ($true) {
        $tentativa++
        $out = Join-Path $root "logs\picking-$hoje-$tentativa.out.log"
        $err = Join-Path $root "logs\picking-$hoje-$tentativa.err.log"
        Write-Log "robô: tentativa $tentativa"
        $p = Start-Process -FilePath $py -ArgumentList "-m", "stocker", "picking", "--sair-no-fim" `
            -WorkingDirectory $root -NoNewWindow -PassThru -Wait `
            -RedirectStandardOutput $out -RedirectStandardError $err
        Write-Log ("robô terminou com código {0}" -f $p.ExitCode)
        if ($p.ExitCode -eq 0) { break }
        if ((Get-Date) -ge [datetime]::ParseExact($Limite, "HH:mm", $null)) {
            Write-Log "passou de $Limite; não reinicia"
            break
        }
        Start-Sleep -Seconds 60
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
