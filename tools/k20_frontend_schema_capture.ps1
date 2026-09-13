param(
  [string]$RequestPath = "audit-requests/k20-frontend-schema-capture.json",
  [string]$OutputDir = ""
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

if (-not [IO.Path]::IsPathRooted($RequestPath)) {
  $RequestPath = Join-Path $env:GITHUB_WORKSPACE $RequestPath
}
if (-not (Test-Path $RequestPath)) { throw "Request file not found: $RequestPath" }
$request = Get-Content -Raw -Encoding UTF8 $RequestPath | ConvertFrom-Json

if ([string]::IsNullOrWhiteSpace($OutputDir)) {
  $OutputDir = Join-Path $env:RUNNER_TEMP 'k20-frontend-schema-capture'
}
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$manifest = @()
foreach ($item in @($request.products)) {
  $id = [int]$item.id
  $url = [string]$item.url
  if ($id -le 0 -or [string]::IsNullOrWhiteSpace($url)) { throw 'Invalid product capture request.' }

  Write-Host "GET frontend id=$id url=$url"
  $response = Invoke-WebRequest -UseBasicParsing -Uri $url -Method Get -MaximumRedirection 5 -TimeoutSec 90 -Headers @{ 'User-Agent'='Mozilla/5.0 K20Audit/1.0' }
  $html = [string]$response.Content
  $htmlPath = Join-Path $OutputDir "product-$id.html"
  $html | Set-Content -Encoding UTF8 $htmlPath

  $regex = New-Object Text.RegularExpressions.Regex('(?is)<script[^>]*type\s*=\s*["'']application/ld\+json["''][^>]*>(.*?)</script>')
  $matches = $regex.Matches($html)
  $index = 0
  foreach ($match in $matches) {
    $index++
    $jsonld = [Net.WebUtility]::HtmlDecode([string]$match.Groups[1].Value).Trim()
    $jsonld | Set-Content -Encoding UTF8 (Join-Path $OutputDir ("product-{0}-jsonld-{1:D2}.json" -f $id,$index))
  }

  $manifest += [ordered]@{
    id = $id
    requested_url = $url
    http_status = [int]$response.StatusCode
    content_length = $html.Length
    jsonld_script_count = $matches.Count
    captured_at_utc = [DateTime]::UtcNow.ToString('o')
  }
  Write-Host "CAPTURE id=$id http=$($response.StatusCode) html_length=$($html.Length) jsonld_scripts=$($matches.Count)"
}

$summary = [ordered]@{
  audit = 'k20-frontend-schema-capture'
  generated_at_utc = [DateTime]::UtcNow.ToString('o')
  repository = $env:GITHUB_REPOSITORY
  workflow = $env:GITHUB_WORKFLOW
  run_id = $env:GITHUB_RUN_ID
  run_attempt = $env:GITHUB_RUN_ATTEMPT
  sha = $env:GITHUB_SHA
  runner_name = $env:RUNNER_NAME
  route = 'GitHub Actions -> self-hosted Windows Runner -> public keshavarz20.com product HTML'
  write_performed = $false
  products = @($manifest)
}
$summary | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 (Join-Path $OutputDir 'summary.json')
Write-Host "CAPTURE_OK products=$($manifest.Count)"
