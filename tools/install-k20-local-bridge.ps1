param(
    [string]$InstallDir = "$env:ProgramData\Keshavarz20Bridge",
    [string]$Repo = 'calibra-dev/keshavarz20-ops',
    [string]$Branch = 'main',
    [string]$QueueDir = 'bridge-v3-queue',
    [string]$ResultDir = 'bridge-v3-results',
    [int]$PollSeconds = 20,
    [string]$WpBaseUrl = 'https://keshavarz20.com'
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Read-ProtectedSecret {
    param([string]$Prompt)
    $secure = Read-Host $Prompt -AsSecureString
    if ($secure.Length -eq 0) { throw "$Prompt cannot be empty." }
    ConvertFrom-SecureString $secure
}

Write-Host ''
Write-Host 'Keshavarz20 GitHub Local Bridge V3 setup' -ForegroundColor Cyan
Write-Host 'Secrets stay on this Windows account and are DPAPI-encrypted.' -ForegroundColor DarkGray
Write-Host ''

$wpUsername = Read-Host 'WordPress username'
if ([string]::IsNullOrWhiteSpace($wpUsername)) { throw 'WordPress username cannot be empty.' }

$githubTokenProtected = Read-ProtectedSecret 'GitHub fine-grained token (Contents: Read and write for keshavarz20-ops)'
$wpPasswordProtected = Read-ProtectedSecret 'WordPress Application Password for the bridge'

New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null

$config = [ordered]@{
    version = 1
    repo = $Repo
    branch = $Branch
    queue_dir = $QueueDir
    result_dir = $ResultDir
    poll_seconds = $PollSeconds
    wp_base_url = $WpBaseUrl
    wp_username = $wpUsername.Trim()
    github_token_protected = $githubTokenProtected
    wp_app_password_protected = $wpPasswordProtected
}
$configPath = Join-Path $InstallDir 'config.json'
$config | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $configPath -Encoding UTF8

$agentSource = Join-Path $PSScriptRoot 'k20-github-local-bridge-agent.ps1'
if (-not (Test-Path -LiteralPath $agentSource)) {
    throw "Agent script not found beside installer: $agentSource"
}
$agentTarget = Join-Path $InstallDir 'k20-github-local-bridge-agent.ps1'
Copy-Item -LiteralPath $agentSource -Destination $agentTarget -Force

$taskName = 'Keshavarz20 GitHub Local Bridge V3'
$escapedAgent = $agentTarget.Replace('"','`"')
$escapedConfig = $configPath.Replace('"','`"')
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$escapedAgent`" -ConfigPath `"$escapedConfig`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1)

try { Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue } catch {}
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description 'Polls GitHub API for Keshavarz20 bridge requests and writes results back without GitHub Actions.' | Out-Null
Start-ScheduledTask -TaskName $taskName
Start-Sleep -Seconds 2

Write-Host ''
Write-Host 'Installed successfully.' -ForegroundColor Green
Write-Host "Config: $configPath"
Write-Host "Agent:  $agentTarget"
Write-Host "Task:   $taskName"
Write-Host ''
Write-Host 'Security note: do not upload config.json or paste its contents into chat.' -ForegroundColor Yellow
Write-Host 'Next test: create one read-only JSON request in bridge-v3-queue and wait for bridge-v3-results.' -ForegroundColor Cyan
