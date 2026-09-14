param(
  [string]$RequestDir = "k20-performance-cwv-requests"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

function Get-Median([double[]]$Values) {
  if (-not $Values -or $Values.Count -eq 0) { return $null }
  $s = @($Values | Sort-Object)
  $n = $s.Count
  if (($n % 2) -eq 1) { return [double]$s[[int][math]::Floor($n / 2)] }
  return ([double]$s[($n / 2) - 1] + [double]$s[$n / 2]) / 2.0
}

function Get-AuditValue($Lh, [string]$Id) {
  $a = $Lh.audits.$Id
  if ($null -eq $a) { return $null }
  return [ordered]@{
    id = $Id
    title = $a.title
    score = $a.score
    numericValue = $a.numericValue
    numericUnit = $a.numericUnit
    displayValue = $a.displayValue
  }
}

function Find-Browser {
  $candidates = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe",
    "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
    "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
  ) | Where-Object { $_ -and (Test-Path $_) }
  if ($candidates.Count -gt 0) { return $candidates[0] }
  foreach ($cmd in @("chrome.exe","msedge.exe","chrome","msedge")) {
    $c = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
  }
  return $null
}

$requestFiles = @(Get-ChildItem -Path $RequestDir -Filter *.json -File -ErrorAction Stop | Sort-Object LastWriteTimeUtc)
if ($requestFiles.Count -eq 0) { throw "No performance request JSON found in $RequestDir" }
$requestFile = $requestFiles[-1].FullName
$request = Get-Content -LiteralPath $requestFile -Raw -Encoding UTF8 | ConvertFrom-Json

if (-not $request.targets -or $request.targets.Count -lt 1) { throw "Request has no targets" }
$runsPerTarget = if ($request.runs_per_target) { [int]$request.runs_per_target } else { 3 }
if ($runsPerTarget -lt 1) { $runsPerTarget = 1 }
if ($runsPerTarget -gt 5) { $runsPerTarget = 5 }
$lhVersion = if ($request.lighthouse_version) { [string]$request.lighthouse_version } else { "12.2.1" }

$outDir = Join-Path $env:RUNNER_TEMP "k20-performance-cwv"
if (Test-Path $outDir) { Remove-Item -Recurse -Force $outDir }
New-Item -ItemType Directory -Path $outDir | Out-Null

$browser = Find-Browser
$node = Get-Command node -ErrorAction SilentlyContinue
$npx = Get-Command npx.cmd -ErrorAction SilentlyContinue
if (-not $npx) { $npx = Get-Command npx -ErrorAction SilentlyContinue }
$curl = Get-Command curl.exe -ErrorAction SilentlyContinue

$envInfo = [ordered]@{
  request_file = $requestFile
  runner_name = $env:RUNNER_NAME
  runner_os = $env:RUNNER_OS
  browser = $browser
  node = if ($node) { (& $node.Source --version 2>$null | Select-Object -First 1) } else { $null }
  npx = if ($npx) { $npx.Source } else { $null }
  lighthouse_requested_version = $lhVersion
  timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
}

Write-Host "=== Keshavarz20 Performance/CWV Audit ==="
Write-Host ("Request: {0}" -f $requestFile)
Write-Host ("Runner: {0} / {1}" -f $envInfo.runner_name, $envInfo.runner_os)
Write-Host ("Browser: {0}" -f $browser)
Write-Host ("Node: {0}" -f $envInfo.node)
Write-Host ("NPX: {0}" -f $envInfo.npx)
Write-Host ("Lighthouse: {0}" -f $lhVersion)

$results = @()
$timingFormat = '{"http_code":%{http_code},"time_namelookup":%{time_namelookup},"time_connect":%{time_connect},"time_appconnect":%{time_appconnect},"time_starttransfer":%{time_starttransfer},"time_total":%{time_total},"size_download":%{size_download},"speed_download":%{speed_download},"num_redirects":%{num_redirects}}'

foreach ($target in $request.targets) {
  $name = [string]$target.name
  $url = [string]$target.url
  $safeName = ($name -replace '[^a-zA-Z0-9._-]', '-')
  Write-Host ""
  Write-Host ("--- Target: {0} ---" -f $name)
  Write-Host $url

  $curlRuns = @()
  if ($curl) {
    for ($i = 1; $i -le $runsPerTarget; $i++) {
      try {
        $raw = & $curl.Source -L -sS -o NUL -w $timingFormat --max-time 60 $url
        $obj = $raw | ConvertFrom-Json
        $curlRuns += [ordered]@{
          run = $i
          http_code = [int]$obj.http_code
          dns_ms = [math]::Round(([double]$obj.time_namelookup * 1000), 1)
          connect_ms = [math]::Round(([double]$obj.time_connect * 1000), 1)
          tls_ms = [math]::Round(([double]$obj.time_appconnect * 1000), 1)
          ttfb_ms = [math]::Round(([double]$obj.time_starttransfer * 1000), 1)
          total_ms = [math]::Round(([double]$obj.time_total * 1000), 1)
          bytes = [int64]$obj.size_download
          redirects = [int]$obj.num_redirects
        }
      } catch {
        $curlRuns += [ordered]@{ run = $i; error = $_.Exception.Message }
      }
    }
  }

  $lhRuns = @()
  $lhError = $null
  if ($browser -and $npx) {
    $env:CHROME_PATH = $browser
    for ($i = 1; $i -le $runsPerTarget; $i++) {
      $jsonPath = Join-Path $outDir ("{0}-lighthouse-run-{1}.json" -f $safeName, $i)
      Write-Host ("Running Lighthouse {0}/{1} for {2}" -f $i, $runsPerTarget, $name)
      try {
        & $npx.Source --yes ("lighthouse@{0}" -f $lhVersion) $url `
          --only-categories=performance `
          --output=json `
          ("--output-path={0}" -f $jsonPath) `
          '--chrome-flags=--headless=new --disable-gpu --no-sandbox --disable-dev-shm-usage --window-size=412,915' `
          --form-factor=mobile `
          --screenEmulation.mobile=true `
          --throttling-method=simulate `
          --quiet
        if ($LASTEXITCODE -ne 0) { throw "Lighthouse exited with code $LASTEXITCODE" }
        if (-not (Test-Path $jsonPath)) { throw "Lighthouse JSON not created" }
        $lh = Get-Content -LiteralPath $jsonPath -Raw -Encoding UTF8 | ConvertFrom-Json

        $oppIds = @(
          'server-response-time','render-blocking-resources','unused-javascript','unused-css-rules',
          'modern-image-formats','uses-responsive-images','offscreen-images','uses-rel-preconnect',
          'font-display','third-party-summary','bootup-time','mainthread-work-breakdown','total-byte-weight'
        )
        $opps = @()
        foreach ($oid in $oppIds) {
          $v = Get-AuditValue $lh $oid
          if ($v) { $opps += $v }
        }

        $lcpSnippet = $null
        try {
          $items = $lh.audits.'largest-contentful-paint-element'.details.items
          if ($items -and $items.Count -gt 0) {
            $candidate = $items[0]
            if ($candidate.items -and $candidate.items.Count -gt 0 -and $candidate.items[0].node) {
              $lcpSnippet = $candidate.items[0].node.snippet
            } elseif ($candidate.node) {
              $lcpSnippet = $candidate.node.snippet
            }
          }
        } catch {}

        $lhRuns += [ordered]@{
          run = $i
          fetchTime = $lh.fetchTime
          finalUrl = $lh.finalUrl
          performance_score = [math]::Round(([double]$lh.categories.performance.score * 100), 0)
          fcp_ms = [math]::Round([double]$lh.audits.'first-contentful-paint'.numericValue, 0)
          lcp_ms = [math]::Round([double]$lh.audits.'largest-contentful-paint'.numericValue, 0)
          cls = [math]::Round([double]$lh.audits.'cumulative-layout-shift'.numericValue, 3)
          tbt_ms = [math]::Round([double]$lh.audits.'total-blocking-time'.numericValue, 0)
          speed_index_ms = [math]::Round([double]$lh.audits.'speed-index'.numericValue, 0)
          tti_ms = if ($lh.audits.'interactive'.numericValue) { [math]::Round([double]$lh.audits.'interactive'.numericValue, 0) } else { $null }
          lh_server_response_ms = if ($lh.audits.'server-response-time'.numericValue) { [math]::Round([double]$lh.audits.'server-response-time'.numericValue, 0) } else { $null }
          total_byte_weight = if ($lh.audits.'total-byte-weight'.numericValue) { [int64]$lh.audits.'total-byte-weight'.numericValue } else { $null }
          lcp_element = $lcpSnippet
          diagnostics = $opps
          raw_json = $jsonPath
        }
      } catch {
        $lhError = $_.Exception.Message
        Write-Warning ("Lighthouse run failed for {0}: {1}" -f $name, $lhError)
      }
    }
  } else {
    $lhError = "Browser or npx unavailable on runner"
  }

  $okCurl = @($curlRuns | Where-Object { $_.ttfb_ms -ne $null })
  $okLh = @($lhRuns | Where-Object { $_.lcp_ms -ne $null })
  $median = [ordered]@{}
  if ($okCurl.Count -gt 0) {
    $median.curl_ttfb_ms = [math]::Round((Get-Median @($okCurl | ForEach-Object { [double]$_.ttfb_ms })), 1)
    $median.curl_total_ms = [math]::Round((Get-Median @($okCurl | ForEach-Object { [double]$_.total_ms })), 1)
  }
  if ($okLh.Count -gt 0) {
    $median.performance_score = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.performance_score })), 0)
    $median.fcp_ms = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.fcp_ms })), 0)
    $median.lcp_ms = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.lcp_ms })), 0)
    $median.cls = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.cls })), 3)
    $median.tbt_ms = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.tbt_ms })), 0)
    $median.speed_index_ms = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.speed_index_ms })), 0)
    $median.lh_server_response_ms = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.lh_server_response_ms } | Where-Object { $_ -ne $null })), 0)
    $median.total_byte_weight = [math]::Round((Get-Median @($okLh | ForEach-Object { [double]$_.total_byte_weight } | Where-Object { $_ -ne $null })), 0)
  }

  Write-Host ("MEDIAN {0}: score={1} FCP={2}ms LCP={3}ms CLS={4} TBT={5}ms SI={6}ms curlTTFB={7}ms LHserver={8}ms bytes={9}" -f `
    $name,$median.performance_score,$median.fcp_ms,$median.lcp_ms,$median.cls,$median.tbt_ms,$median.speed_index_ms,$median.curl_ttfb_ms,$median.lh_server_response_ms,$median.total_byte_weight)

  if ($okLh.Count -gt 0) {
    $last = $okLh[-1]
    if ($last.lcp_element) { Write-Host ("LCP_ELEMENT {0}: {1}" -f $name, $last.lcp_element) }
    foreach ($d in @($last.diagnostics)) {
      if ($d.displayValue -or ($d.numericValue -and [double]$d.numericValue -gt 0)) {
        Write-Host ("DIAG {0} {1}: score={2} numeric={3} {4} display={5}" -f $name,$d.id,$d.score,$d.numericValue,$d.numericUnit,$d.displayValue)
      }
    }
  }

  $results += [ordered]@{
    name = $name
    url = $url
    curl_runs = $curlRuns
    lighthouse_runs = $lhRuns
    lighthouse_error = $lhError
    median = $median
  }
}

$report = [ordered]@{
  stage = "PERFORMANCE_CWV_MOBILE_BASELINE"
  generated_utc = (Get-Date).ToUniversalTime().ToString("o")
  request = $request
  environment = $envInfo
  thresholds = [ordered]@{
    field_lcp_good_ms = 2500
    field_inp_good_ms = 200
    field_cls_good = 0.1
    lab_tbt_target_ms = 200
    note = "Lighthouse cannot directly measure real-user INP without interactions; TBT is used only as a lab diagnostic proxy."
  }
  results = $results
}

$summaryPath = Join-Path $outDir "summary.json"
$report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $summaryPath -Encoding UTF8

$md = @()
$md += "# Keshavarz20 Performance / CWV Mobile Baseline"
$md += ""
$md += "Generated: $($report.generated_utc)"
$md += ""
$md += "| Target | Perf | FCP ms | LCP ms | CLS | TBT ms | Speed Index ms | Curl TTFB ms | LH Server ms | Bytes |"
$md += "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
foreach ($r in $results) {
  $m = $r.median
  $md += "| $($r.name) | $($m.performance_score) | $($m.fcp_ms) | $($m.lcp_ms) | $($m.cls) | $($m.tbt_ms) | $($m.speed_index_ms) | $($m.curl_ttfb_ms) | $($m.lh_server_response_ms) | $($m.total_byte_weight) |"
}
$md += ""
$md += "> Field CWV good thresholds: LCP <= 2500 ms, INP <= 200 ms, CLS <= 0.1 at the 75th percentile. Lighthouse TBT is diagnostic only and is not a substitute for field INP."
$mdPath = Join-Path $outDir "summary.md"
$md -join "`n" | Set-Content -LiteralPath $mdPath -Encoding UTF8

Write-Host ""
Write-Host "SUMMARY_JSON=$summaryPath"
Write-Host "SUMMARY_MD=$mdPath"
Write-Host "=== Audit complete ==="
