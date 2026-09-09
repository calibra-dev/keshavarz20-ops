$ErrorActionPreference = 'Stop'

Write-Host 'Recovering Keshavarz20 Windows execution channels...' -ForegroundColor Cyan

# Restart the GitHub Actions runner service without assuming its generated service name.
$runnerServices = @(Get-Service | Where-Object {
    $_.Name -like 'actions.runner.*' -or
    $_.DisplayName -like '*GitHub Actions Runner*' -or
    $_.DisplayName -like '*keshavarz20-windows-runner*'
})

if ($runnerServices.Count -eq 0) {
    Write-Warning 'No GitHub Actions runner Windows service was found.'
} else {
    foreach ($svc in $runnerServices) {
        Write-Host "Restarting runner service: $($svc.Name) [$($svc.Status)]"
        if ($svc.Status -eq 'Running') {
            Restart-Service -Name $svc.Name -Force
        } else {
            Start-Service -Name $svc.Name
        }
        $svc.WaitForStatus('Running', [TimeSpan]::FromSeconds(30))
    }
}

# Restart the local GitHub->WordPress Bridge scheduled task installed by this repo.
$taskNames = @('Keshavarz20 GitHub Local Bridge V3','Keshavarz20-GitHub-Bridge-Agent')
$task = $null
foreach ($name in $taskNames) {
    $candidate = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if ($candidate) { $task = $candidate; break }
}

if (-not $task) {
    Write-Warning 'Keshavarz20 local Bridge scheduled task was not found.'
} else {
    Write-Host "Restarting Bridge task: $($task.TaskName)"
    try { Stop-ScheduledTask -TaskName $task.TaskName -ErrorAction SilentlyContinue } catch {}
    Start-ScheduledTask -TaskName $task.TaskName
}

Start-Sleep -Seconds 3

Write-Host ''
Write-Host 'Runner services:' -ForegroundColor Cyan
$runnerServices | ForEach-Object { Get-Service -Name $_.Name | Select-Object Name, Status, StartType }

Write-Host ''
Write-Host 'Bridge task:' -ForegroundColor Cyan
if ($task) { Get-ScheduledTask -TaskName $task.TaskName | Select-Object TaskName, State }

Write-Host ''
Write-Host 'Recovery command completed. No WordPress product data or Git state was changed.' -ForegroundColor Green
