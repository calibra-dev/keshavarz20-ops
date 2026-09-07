param(
    [string]$TaskName = 'Keshavarz20 GitHub Local Bridge V3',
    [int]$StaleMinutes = 2
)

$ErrorActionPreference = 'Stop'

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $task) {
    throw "Scheduled task '$TaskName' was not found. Re-run install-k20-local-bridge.ps1."
}

$logPath = Join-Path $env:ProgramData 'Keshavarz20Bridge\agent.log'
$restartNeeded = ($task.State -ne 'Running')

if (-not $restartNeeded -and (Test-Path -LiteralPath $logPath)) {
    $age = (Get-Date) - (Get-Item -LiteralPath $logPath).LastWriteTime
    if ($age.TotalMinutes -gt $StaleMinutes) {
        $restartNeeded = $true
    }
}

if ($restartNeeded) {
    if ($task.State -eq 'Running') {
        Stop-ScheduledTask -TaskName $TaskName
        Start-Sleep -Seconds 1
    }
    Start-ScheduledTask -TaskName $TaskName
    Start-Sleep -Seconds 2
}

$task = Get-ScheduledTask -TaskName $TaskName
$info = Get-ScheduledTaskInfo -TaskName $TaskName

[pscustomobject]@{
    TaskName       = $TaskName
    State          = $task.State
    LastRunTime    = $info.LastRunTime
    LastTaskResult = $info.LastTaskResult
    NextRunTime    = $info.NextRunTime
    Restarted      = $restartNeeded
} | Format-List

if (Test-Path -LiteralPath $logPath) {
    Write-Host "`nLast 20 bridge log lines:"
    Get-Content -LiteralPath $logPath -Tail 20
}
