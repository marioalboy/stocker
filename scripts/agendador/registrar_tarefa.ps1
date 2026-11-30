<#
Registra no Agendador de Tarefas a tarefa "Stocker picking": dias úteis às 09:00, roda
stocker_diario.ps1 (abre o MT5, roda o robô, fecha o MT5 no fim do dia).

Executa sem depender de sessão aberta (logon S4U: não guarda senha do Windows; o acesso
à internet funciona, compartilhamentos de rede não). Se o PC estiver dormindo, acorda;
se estiver desligado às 09:00, roda assim que ligar.

Uso: powershell -ExecutionPolicy Bypass -File scripts\agendador\registrar_tarefa.ps1
Remover: Unregister-ScheduledTask -TaskName "Stocker picking" -Confirm:$false
#>
param([string]$Hora = "09:00", [string]$Nome = "Stocker picking")
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$script = Join-Path $PSScriptRoot "stocker_diario.ps1"

$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$script`"" `
    -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Weekly -At $Hora `
    -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType S4U -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 10) -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $Nome -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings `
    -Description "Stocker: MT5 + robô de stock picking na conta DEMO (abre 09:00, fecha no fim do dia)" `
    -Force | Out-Null
Get-ScheduledTask -TaskName $Nome | Select-Object TaskName, State,
    @{n = "Logon"; e = { $_.Principal.LogonType } },
    @{n = "Próxima execução"; e = { (Get-ScheduledTaskInfo $_).NextRunTime } }
