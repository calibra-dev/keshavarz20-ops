param([string]$RequestDir = "k20-cls-trace-requests")
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$requestFiles = @(Get-ChildItem -Path $RequestDir -Filter *.json -File | Sort-Object LastWriteTimeUtc)
if ($requestFiles.Count -eq 0) { throw "No CLS trace request found" }
$request = Get-Content -LiteralPath $requestFiles[-1].FullName -Raw -Encoding UTF8 | ConvertFrom-Json
$url = [string]$request.url

$outDir = Join-Path $env:RUNNER_TEMP "k20-cls-trace"
if (Test-Path $outDir) { Remove-Item -Recurse -Force $outDir }
New-Item -ItemType Directory -Path $outDir | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $env:APPDATA 'npm') | Out-Null

$chromeCandidates = @(
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
  "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
) | Where-Object { $_ -and (Test-Path $_) }
if ($chromeCandidates.Count -eq 0) { throw "Chrome not found" }
$env:CHROME_PATH = $chromeCandidates[0]
$npx = (Get-Command npx.cmd -ErrorAction Stop).Source
$base = Join-Path $outDir "k60-cls"

Write-Host "Capturing Lighthouse trace for CLS diagnostics: $url"
& $npx --yes 'lighthouse@12.2.1' $url `
  --only-categories=performance `
  --output=json `
  ("--output-path={0}.report.json" -f $base) `
  --save-assets `
  '--chrome-flags=--headless=new --disable-gpu --no-sandbox --disable-dev-shm-usage --window-size=412,915' `
  --form-factor=mobile `
  --screenEmulation.mobile=true `
  --throttling-method=simulate `
  --quiet
if ($LASTEXITCODE -ne 0) { throw "Lighthouse trace capture failed: $LASTEXITCODE" }

Get-ChildItem -Path $outDir | ForEach-Object { Write-Host ("TRACE_FILE {0} {1}" -f $_.Name,$_.Length) }
