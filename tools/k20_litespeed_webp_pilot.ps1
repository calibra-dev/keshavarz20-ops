param(
  [Parameter(Mandatory = $true)][string]$RequestPath,
  [Parameter(Mandatory = $true)][string]$OutputPath
)

$ErrorActionPreference = 'Stop'

function Fail([string]$Message) { throw $Message }

$base = $env:WP_BASE_URL
$user = $env:WP_USERNAME
$pass = $env:WP_APP_PASSWORD
if ([string]::IsNullOrWhiteSpace($base) -or [string]::IsNullOrWhiteSpace($user) -or [string]::IsNullOrWhiteSpace($pass)) {
  Fail 'Required WordPress secrets are missing.'
}
$base = $base.TrimEnd('/')

if (-not (Test-Path -LiteralPath $RequestPath)) { Fail "Request file not found: $RequestPath" }
$request = Get-Content -Raw -LiteralPath $RequestPath | ConvertFrom-Json
if (-not $request.ids -or @($request.ids).Count -lt 1) { Fail 'Request must contain a non-empty ids array.' }

$authText = "$user`:$pass"
$authValue = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($authText))
$wpHeaders = @{ Authorization = "Basic $authValue"; Accept = 'application/json' }

function Get-HeadResult([string]$Url, [bool]$PreferWebp = $false) {
  $headers = @{}
  if ($PreferWebp) {
    $headers['Accept'] = 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8'
  }
  try {
    $r = Invoke-WebRequest -Uri $Url -Method Head -Headers $headers -MaximumRedirection 5 -UseBasicParsing -TimeoutSec 60
    $ct = [string]$r.Headers['Content-Type']
    $clRaw = [string]$r.Headers['Content-Length']
    $cl = 0L
    if (-not [string]::IsNullOrWhiteSpace($clRaw)) { [void][long]::TryParse($clRaw, [ref]$cl) }
    return [ordered]@{
      ok = $true
      status = [int]$r.StatusCode
      content_type = $ct
      content_length = $cl
      final_url = [string]$r.BaseResponse.ResponseUri.AbsoluteUri
    }
  }
  catch {
    $status = 0
    $ct = ''
    $cl = 0L
    if ($_.Exception.Response) {
      try { $status = [int]$_.Exception.Response.StatusCode } catch {}
      try { $ct = [string]$_.Exception.Response.Headers['Content-Type'] } catch {}
      try {
        $clRaw = [string]$_.Exception.Response.Headers['Content-Length']
        if (-not [string]::IsNullOrWhiteSpace($clRaw)) { [void][long]::TryParse($clRaw, [ref]$cl) }
      } catch {}
    }
    return [ordered]@{
      ok = $false
      status = $status
      content_type = $ct
      content_length = $cl
      final_url = $Url
      error = $_.Exception.Message
    }
  }
}

$results = New-Object System.Collections.Generic.List[object]
foreach ($rawId in @($request.ids)) {
  $id = [int]$rawId
  if ($id -lt 1) { continue }

  $mediaUrl = "$base/wp-json/wp/v2/media/$id?context=edit&_fields=id,source_url,mime_type,media_details,parent"
  try {
    $media = Invoke-RestMethod -Uri $mediaUrl -Method Get -Headers $wpHeaders -TimeoutSec 60
  }
  catch {
    $results.Add([pscustomobject][ordered]@{
      id = $id
      media_read_ok = $false
      error = $_.Exception.Message
    })
    continue
  }

  $source = [string]$media.source_url
  $webpUrl = "$source.webp"
  $orig = Get-HeadResult -Url $source
  $webp = Get-HeadResult -Url $webpUrl
  $negotiated = Get-HeadResult -Url $source -PreferWebp $true

  $origBytes = [long]$orig.content_length
  $webpBytes = [long]$webp.content_length
  $savingPct = $null
  if ($origBytes -gt 0 -and $webpBytes -gt 0) {
    $savingPct = [math]::Round((1.0 - ($webpBytes / [double]$origBytes)) * 100.0, 2)
  }

  $webpExists = ($webp.ok -and $webp.status -ge 200 -and $webp.status -lt 400 -and ([string]$webp.content_type).ToLowerInvariant().Contains('image/webp'))
  $webpSmaller = ($webpExists -and $origBytes -gt 0 -and $webpBytes -gt 0 -and $webpBytes -lt $origBytes)
  $servedWebp = ($negotiated.ok -and ([string]$negotiated.content_type).ToLowerInvariant().Contains('image/webp'))

  $width = $null
  $height = $null
  try { $width = [int]$media.media_details.width } catch {}
  try { $height = [int]$media.media_details.height } catch {}

  $results.Add([pscustomobject][ordered]@{
    id = $id
    media_read_ok = $true
    mime_type = [string]$media.mime_type
    parent = [int]$media.parent
    width = $width
    height = $height
    source_url = $source
    original_status = [int]$orig.status
    original_content_type = [string]$orig.content_type
    original_bytes = $origBytes
    webp_url = $webpUrl
    webp_status = [int]$webp.status
    webp_content_type = [string]$webp.content_type
    webp_bytes = $webpBytes
    webp_exists = [bool]$webpExists
    webp_smaller = [bool]$webpSmaller
    saving_pct = $savingPct
    negotiated_content_type = [string]$negotiated.content_type
    served_webp_with_accept = [bool]$servedWebp
  })
}

$good = @($results | Where-Object { $_.media_read_ok })
$withWebp = @($good | Where-Object { $_.webp_exists })
$smaller = @($good | Where-Object { $_.webp_smaller })
$served = @($good | Where-Object { $_.served_webp_with_accept })
$savings = @($good | Where-Object { $null -ne $_.saving_pct } | ForEach-Object { [double]$_.saving_pct })
$avgSaving = $null
if ($savings.Count -gt 0) { $avgSaving = [math]::Round(($savings | Measure-Object -Average).Average, 2) }

$summary = [ordered]@{
  requested_ids = @($request.ids).Count
  media_reads_ok = $good.Count
  webp_exists = $withWebp.Count
  webp_smaller = $smaller.Count
  served_webp_with_accept = $served.Count
  average_saving_pct = $avgSaving
  pass_threshold = '>=95% WebP exists, >=90% WebP smaller, originals remain reachable'
  pilot_pass = ($good.Count -gt 0 -and ($withWebp.Count / [double]$good.Count) -ge 0.95 -and ($smaller.Count / [double]$good.Count) -ge 0.90)
  originals_deleted = $false
  originals_deleted_reason = 'Intentionally false: LiteSpeed/WordPress require original files for metadata, fallback, direct URLs, and safe rollback.'
}

$out = [ordered]@{
  generated_utc = [DateTime]::UtcNow.ToString('o')
  request = $request
  summary = $summary
  results = $results
}

$dir = Split-Path -Parent $OutputPath
if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
$out | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $OutputPath -Encoding UTF8
Write-Host ($summary | ConvertTo-Json -Compress)
