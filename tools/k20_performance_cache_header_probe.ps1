param([string]$RequestDir = "k20-performance-header-requests")
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$requestFiles = @(Get-ChildItem -Path $RequestDir -Filter *.json -File | Sort-Object LastWriteTimeUtc)
if ($requestFiles.Count -eq 0) { throw "No header probe request found" }
$request = Get-Content -LiteralPath $requestFiles[-1].FullName -Raw -Encoding UTF8 | ConvertFrom-Json
$curl = (Get-Command curl.exe -ErrorAction Stop).Source
$outDir = Join-Path $env:RUNNER_TEMP "k20-performance-headers"
if (Test-Path $outDir) { Remove-Item -Recurse -Force $outDir }
New-Item -ItemType Directory -Path $outDir | Out-Null

$wanted = @('server','cache-control','age','vary','content-encoding','content-length','x-litespeed-cache','x-litespeed-cache-control','x-cache','x-cache-handler','cf-cache-status','x-powered-by','link')
$report = @()
foreach ($target in $request.targets) {
  $runs = @()
  for ($i=1; $i -le 3; $i++) {
    $headerFile = Join-Path $outDir ("headers-{0}-{1}.txt" -f $target.name,$i)
    $timingFormat = '{"http_code":%{http_code},"time_starttransfer":%{time_starttransfer},"time_total":%{time_total},"size_download":%{size_download},"num_redirects":%{num_redirects}}'
    $timingRaw = & $curl -L -sS -D $headerFile -o NUL -w $timingFormat --max-time 60 $target.url
    $timing = $timingRaw | ConvertFrom-Json
    $rawHeaders = Get-Content -LiteralPath $headerFile -Raw -Encoding UTF8
    $blocks = @($rawHeaders -split "`r?`n`r?`n" | Where-Object { $_ -match '^HTTP/' })
    $finalBlock = if ($blocks.Count -gt 0) { $blocks[-1] } else { $rawHeaders }
    $parsed = [ordered]@{}
    foreach ($line in ($finalBlock -split "`r?`n")) {
      if ($line -match '^([^:]+):\s*(.*)$') {
        $key = $matches[1].Trim().ToLowerInvariant()
        if ($wanted -contains $key) { $parsed[$key] = $matches[2].Trim() }
      }
    }
    $run = [ordered]@{
      run=$i
      http_code=[int]$timing.http_code
      ttfb_ms=[math]::Round(([double]$timing.time_starttransfer*1000),1)
      total_ms=[math]::Round(([double]$timing.time_total*1000),1)
      bytes=[int64]$timing.size_download
      redirects=[int]$timing.num_redirects
      headers=$parsed
    }
    $runs += $run
    Write-Host ("HEADER_PROBE {0} run={1} status={2} ttfb={3}ms total={4}ms server={5} litespeed={6} cacheHandler={7} age={8}" -f $target.name,$i,$run.http_code,$run.ttfb_ms,$run.total_ms,$parsed['server'],$parsed['x-litespeed-cache'],$parsed['x-cache-handler'],$parsed['age'])
  }
  $report += [ordered]@{name=$target.name;url=$target.url;runs=$runs}
}

$out = [ordered]@{generated_utc=(Get-Date).ToUniversalTime().ToString('o'); runner=$env:RUNNER_NAME; proxy_http=$env:HTTP_PROXY; proxy_https=$env:HTTPS_PROXY; results=$report}
$out | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $outDir 'headers-summary.json') -Encoding UTF8
Write-Host "HEADER_SUMMARY=$(Join-Path $outDir 'headers-summary.json')"
