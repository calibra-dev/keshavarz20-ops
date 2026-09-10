$ErrorActionPreference = 'Stop'
$sourcePath = Join-Path $env:GITHUB_WORKSPACE 'scripts\keshavarz20-indexnow-bootstrap-v4.ps1'
$tempPath = Join-Path $env:RUNNER_TEMP 'keshavarz20-indexnow-bootstrap-v4-runtime.ps1'
$text = Get-Content -Raw -LiteralPath $sourcePath
$text = $text.Replace('/contents/$encodedPath?ref=$([Uri]::EscapeDataString($Ref))','/contents/$($encodedPath)?ref=$([Uri]::EscapeDataString($Ref))')
$text = $text.Replace('$keyUrl = "$base/$apiKey.txt"','$keyUrl = "$base/$($apiKey).txt"')
$text = $text.Replace('    Write-Error "INDEXNOW_BOOTSTRAP_FAILED stage=$stage error=$msg"','    Write-Host "INDEXNOW_BOOTSTRAP_FAILED stage=$stage error=$msg"')
Set-Content -LiteralPath $tempPath -Value $text -Encoding UTF8
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $tempPath
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
