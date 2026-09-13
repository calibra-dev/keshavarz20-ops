param(
  [Parameter(Mandatory=$true)] [string]$ConfigPath
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
$config = Get-Content -Raw -LiteralPath $ConfigPath -Encoding UTF8 | ConvertFrom-Json
$urls = @($config.urls)
if ($urls.Count -eq 0) { throw 'Config must contain urls[]' }

Add-Type -AssemblyName System.Net.Http
$handler = New-Object System.Net.Http.HttpClientHandler
$handler.AllowAutoRedirect = $false
$handler.AutomaticDecompression = [System.Net.DecompressionMethods]::GZip -bor [System.Net.DecompressionMethods]::Deflate
$client = New-Object System.Net.Http.HttpClient($handler)
$client.Timeout = [TimeSpan]::FromSeconds(40)
$client.DefaultRequestHeaders.TryAddWithoutValidation('User-Agent','Keshavarz20-SEO-Indexability-Probe/1.0') | Out-Null
$client.DefaultRequestHeaders.TryAddWithoutValidation('Accept','text/html,application/xhtml+xml') | Out-Null

function HtmlDecode([string]$text) {
  if ($null -eq $text) { return $null }
  return [System.Net.WebUtility]::HtmlDecode($text)
}

function First-Match([string]$html,[string]$pattern) {
  $m = [regex]::Match($html,$pattern,[System.Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [System.Text.RegularExpressions.RegexOptions]::Singleline)
  if (-not $m.Success) { return $null }
  return (HtmlDecode $m.Groups[1].Value).Trim()
}

function Strip-Tags([string]$html) {
  if ([string]::IsNullOrWhiteSpace($html)) { return $null }
  return (HtmlDecode ([regex]::Replace($html,'<[^>]+>',' '))).Replace("`r",' ').Replace("`n",' ').Trim() -replace '\s+',' '
}

$results = @()
foreach ($inputUrl in $urls) {
  $current = [string]$inputUrl
  $chain = @()
  $html = $null
  $status = $null
  $headersOut = @{}
  $finalUrl = $current
  try {
    for ($hop = 0; $hop -lt 8; $hop++) {
      $response = $client.GetAsync($current).GetAwaiter().GetResult()
      $status = [int]$response.StatusCode
      $location = $null
      if ($response.Headers.Location) {
        $location = [string]$response.Headers.Location
        if (-not [Uri]::IsWellFormedUriString($location,[UriKind]::Absolute)) {
          $location = ([Uri]::new([Uri]$current,$location)).AbsoluteUri
        }
      }
      $chain += [ordered]@{ url=$current; status=$status; location=$location }
      if ($status -ge 300 -and $status -lt 400 -and $location) {
        $current = $location
        continue
      }
      $finalUrl = $current
      $html = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
      foreach ($h in $response.Headers) { $headersOut[$h.Key] = ($h.Value -join ', ') }
      foreach ($h in $response.Content.Headers) { $headersOut[$h.Key] = ($h.Value -join ', ') }
      break
    }

    $title = First-Match $html '<title[^>]*>(.*?)</title>'
    $canonical = First-Match $html '<link[^>]+rel=["'']canonical["''][^>]+href=["'']([^"'']+)["'']'
    if (-not $canonical) { $canonical = First-Match $html '<link[^>]+href=["'']([^"'']+)["''][^>]+rel=["'']canonical["'']' }
    $robots = First-Match $html '<meta[^>]+name=["'']robots["''][^>]+content=["'']([^"'']+)["'']'
    if (-not $robots) { $robots = First-Match $html '<meta[^>]+content=["'']([^"'']+)["''][^>]+name=["'']robots["'']' }
    $h1Raw = First-Match $html '<h1[^>]*>(.*?)</h1>'
    $h1 = Strip-Tags $h1Raw
    $xRobots = $null
    if ($headersOut.ContainsKey('X-Robots-Tag')) { $xRobots = $headersOut['X-Robots-Tag'] }

    $results += [ordered]@{
      input_url = [string]$inputUrl
      final_url = $finalUrl
      final_status = $status
      redirect_chain = $chain
      canonical = $canonical
      robots_meta = $robots
      x_robots_tag = $xRobots
      title = $title
      h1 = $h1
      html_length = if ($html) { $html.Length } else { 0 }
    }
  } catch {
    $results += [ordered]@{
      input_url=[string]$inputUrl; final_url=$finalUrl; final_status=$status; redirect_chain=$chain;
      error=$_.Exception.Message
    }
  }
}

Write-Host ('URL_PROBE=' + ($results | ConvertTo-Json -Depth 16 -Compress))
Write-Host ("URL_PROBE_OK={0}" -f $results.Count)
$client.Dispose()
$handler.Dispose()
