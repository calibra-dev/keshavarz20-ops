param(
  [string]$RequestPath = "audit-requests/k20-cache-probe.json",
  [string]$OutputDir = ""
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

if (-not [IO.Path]::IsPathRooted($RequestPath)) { $RequestPath = Join-Path $env:GITHUB_WORKSPACE $RequestPath }
$request = Get-Content -Raw -Encoding UTF8 $RequestPath | ConvertFrom-Json
if ([string]::IsNullOrWhiteSpace($OutputDir)) { $OutputDir = Join-Path $env:RUNNER_TEMP 'k20-cache-probe' }
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

function Capture([string]$label,[string]$url) {
  Write-Host "GET $label $url"
  $r = Invoke-WebRequest -UseBasicParsing -Uri $url -Method Get -MaximumRedirection 5 -TimeoutSec 90 -Headers @{ 'User-Agent'='Mozilla/5.0 K20CacheProbe/1.0'; 'Cache-Control'='no-cache'; 'Pragma'='no-cache' }
  [string]$r.Content | Set-Content -Encoding UTF8 (Join-Path $OutputDir "$label.html")
  $headers = [ordered]@{}
  foreach ($key in $r.Headers.Keys) { $headers[[string]$key] = [string]$r.Headers[$key] }
  $headers | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $OutputDir "$label-headers.json")
  $info = [ordered]@{ label=$label; url=$url; http_status=[int]$r.StatusCode; content_length=([string]$r.Content).Length; headers=$headers }
  Write-Host "PROBE label=$label http=$($r.StatusCode) len=$(([string]$r.Content).Length) x_litespeed_cache='$($r.Headers['X-LiteSpeed-Cache'])' age='$($r.Headers['Age'])'"
  return $info
}

$baseUrl = [string]$request.url
$sep = '?'
if ($baseUrl.Contains('?')) { $sep = '&' }
$token = [Uri]::EscapeDataString([string]$request.cache_buster)
$normal = Capture 'normal' $baseUrl
$busted = Capture 'cache-busted' ($baseUrl + $sep + 'k20audit=' + $token)

$summary = [ordered]@{
  audit='k20-cache-probe'
  generated_at_utc=[DateTime]::UtcNow.ToString('o')
  repository=$env:GITHUB_REPOSITORY
  workflow=$env:GITHUB_WORKFLOW
  run_id=$env:GITHUB_RUN_ID
  sha=$env:GITHUB_SHA
  runner_name=$env:RUNNER_NAME
  route='GitHub Actions -> self-hosted Windows Runner -> public product URL'
  write_performed=$false
  product_id=$request.product_id
  normal=$normal
  cache_busted=$busted
}
$summary | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 (Join-Path $OutputDir 'summary.json')
Write-Host 'CACHE_PROBE_OK'
