param(
  [Parameter(Mandatory=$true)] [string]$ConfigPath
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
$config = Get-Content -Raw -LiteralPath $ConfigPath -Encoding UTF8 | ConvertFrom-Json
$sourceUrl = [string]$config.source_url
$needles = @($config.target_contains)
if ([string]::IsNullOrWhiteSpace($sourceUrl)) { throw 'source_url required' }
if ($needles.Count -eq 0) { throw 'target_contains[] required' }

$response = Invoke-WebRequest -Uri $sourceUrl -UseBasicParsing -MaximumRedirection 8 -TimeoutSec 120 -Headers @{ 'User-Agent'='Keshavarz20-Internal-Link-Probe/1.0' }
$html = [string]$response.Content
$links = @()
$matches = [regex]::Matches($html,'<a\b[^>]*href=["'']([^"'']+)["''][^>]*>(.*?)</a>',[Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [Text.RegularExpressions.RegexOptions]::Singleline)
foreach ($m in $matches) {
  $href = [Net.WebUtility]::HtmlDecode($m.Groups[1].Value)
  $anchor = [regex]::Replace($m.Groups[2].Value,'<[^>]+>',' ')
  $anchor = ([Net.WebUtility]::HtmlDecode($anchor) -replace '\s+',' ').Trim()
  foreach ($needle in $needles) {
    if ($href.IndexOf([string]$needle,[StringComparison]::OrdinalIgnoreCase) -ge 0) {
      $links += [ordered]@{ href=$href; anchor=$anchor; matched=[string]$needle }
      break
    }
  }
}
$result = [ordered]@{
  source_url=$sourceUrl
  status=[int]$response.StatusCode
  final_url=[string]$response.BaseResponse.ResponseUri.AbsoluteUri
  html_length=$html.Length
  matched_link_count=$links.Count
  links=$links
}
Write-Host ('INTERNAL_LINK_PROBE=' + ($result | ConvertTo-Json -Depth 12 -Compress))
Write-Host "INTERNAL_LINK_PROBE_OK=$($links.Count)"
