param([string]$RequestDir = "k20-p0-cache-ttfb-requests")
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

function Median([double[]]$Values) {
  if (-not $Values -or $Values.Count -eq 0) { return $null }
  $s = @($Values | Sort-Object)
  $n = $s.Count
  if (($n % 2) -eq 1) { return [double]$s[[int][math]::Floor($n/2)] }
  return ([double]$s[($n/2)-1] + [double]$s[$n/2]) / 2
}

function Parse-FinalHeaders([string]$Raw) {
  $blocks = @($Raw -split "`r?`n`r?`n" | Where-Object { $_ -match '^HTTP/' })
  $b = if ($blocks.Count -gt 0) { $blocks[-1] } else { $Raw }
  $map = [ordered]@{}
  foreach ($line in ($b -split "`r?`n")) {
    if ($line -match '^([^:]+):\s*(.*)$') {
      $k = $matches[1].Trim().ToLowerInvariant()
      $v = $matches[2].Trim()
      if ($map.Contains($k)) {
        if ($map[$k] -is [System.Array]) { $map[$k] += $v } else { $map[$k] = @($map[$k], $v) }
      } else { $map[$k] = $v }
    }
  }
  return $map
}

$files = @(Get-ChildItem -Path $RequestDir -Filter *.json -File | Sort-Object LastWriteTimeUtc)
if ($files.Count -eq 0) { throw "No P0 cache/TTFB request found" }
$requestFile = $files[-1].FullName
$request = Get-Content -LiteralPath $requestFile -Raw -Encoding UTF8 | ConvertFrom-Json
$curl = (Get-Command curl.exe -ErrorAction Stop).Source
$outDir = Join-Path $env:RUNNER_TEMP "k20-p0-cache-ttfb"
if (Test-Path $outDir) { Remove-Item -Recurse -Force $outDir }
New-Item -ItemType Directory -Path $outDir | Out-Null

$desktopUA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/152.0.0.0 Safari/537.36'
$mobileUA = 'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 Chrome/152.0.0.0 Mobile Safari/537.36'
$timingFmt = '%{http_code}|%{http_version}|%{remote_ip}|%{time_namelookup}|%{time_connect}|%{time_appconnect}|%{time_starttransfer}|%{time_total}|%{size_download}|%{num_redirects}'

$all = @()
foreach ($target in $request.targets) {
  $targetRuns = @()
  foreach ($route in @('proxy','direct')) {
    $baseArgs = @('-L','-sS','--max-time','45','-H','Cookie:','-H','Accept-Encoding: gzip, br')
    if ($route -eq 'direct') { $baseArgs += @('--noproxy','*') }

    $variants = @()
    for ($i=1; $i -le 5; $i++) { $variants += [pscustomobject]@{name='clean';seq=$i;ua=$desktopUA;extra=@();url=$target.url} }
    if ($target.kind -eq 'html') {
      $variants += [pscustomobject]@{name='no-cache';seq=1;ua=$desktopUA;extra=@('-H','Cache-Control: no-cache');url=$target.url}
      $sep = if ($target.url -match '\?') { '&' } else { '?' }
      $variants += [pscustomobject]@{name='utm';seq=1;ua=$desktopUA;extra=@();url=($target.url + $sep + 'utm_source=k20diag&utm_medium=cacheprobe')}
      $variants += [pscustomobject]@{name='mobile';seq=1;ua=$mobileUA;extra=@();url=$target.url}
    }

    foreach ($v in $variants) {
      $safe = ($target.name + '-' + $route + '-' + $v.name + '-' + $v.seq) -replace '[^a-zA-Z0-9._-]','-'
      $hfile = Join-Path $outDir ($safe + '.headers.txt')
      $args = @($baseArgs) + @('-A',$v.ua,'-D',$hfile,'-o','NUL','-w',$timingFmt) + @($v.extra) + @($v.url)
      try {
        $rawTiming = (& $curl @args | Out-String).Trim()
        if ($LASTEXITCODE -ne 0) { throw "curl exit $LASTEXITCODE" }
        $parts = @($rawTiming -split '\|', 10)
        if ($parts.Count -ne 10) { throw "Unexpected curl timing output: $rawTiming" }
        $rawHeaders = Get-Content -LiteralPath $hfile -Raw -Encoding UTF8
        $headers = Parse-FinalHeaders $rawHeaders
        $row = [ordered]@{
          target=$target.name; kind=$target.kind; route=$route; variant=$v.name; seq=$v.seq
          status=[int]$parts[0]; http_version=$parts[1]; remote_ip=$parts[2]
          dns_ms=[math]::Round(([double]$parts[3]*1000),1)
          connect_ms=[math]::Round(([double]$parts[4]*1000),1)
          tls_ms=[math]::Round(([double]$parts[5]*1000),1)
          ttfb_ms=[math]::Round(([double]$parts[6]*1000),1)
          total_ms=[math]::Round(([double]$parts[7]*1000),1)
          bytes=[int64]([double]$parts[8]); redirects=[int]$parts[9]; headers=$headers
        }
      } catch {
        $row = [ordered]@{target=$target.name;kind=$target.kind;route=$route;variant=$v.name;seq=$v.seq;error=$_.Exception.Message}
      }
      $targetRuns += $row
      if ($row.error) {
        Write-Host ("P0PROBE {0} {1} {2}#{3} ERROR={4}" -f $target.name,$route,$v.name,$v.seq,$row.error)
      } else {
        Write-Host ("P0PROBE {0} {1} {2}#{3} status={4} http={5} ip={6} dns={7}ms tls={8}ms ttfb={9}ms total={10}ms cache={11} cachectl={12} setcookie={13}" -f $target.name,$route,$v.name,$v.seq,$row.status,$row.http_version,$row.remote_ip,$row.dns_ms,$row.tls_ms,$row.ttfb_ms,$row.total_ms,$row.headers['x-litespeed-cache'],$row.headers['cache-control'],[bool]$row.headers['set-cookie'])
      }
    }
  }

  $summary = [ordered]@{}
  foreach ($route in @('proxy','direct')) {
    $clean = @($targetRuns | Where-Object { $_.route -eq $route -and $_.variant -eq 'clean' -and -not $_.error })
    if ($clean.Count -gt 0) {
      $summary[$route] = [ordered]@{
        count=$clean.Count
        median_ttfb_ms=[math]::Round((Median @($clean | ForEach-Object { [double]$_.ttfb_ms })),1)
        median_total_ms=[math]::Round((Median @($clean | ForEach-Object { [double]$_.total_ms })),1)
        first_ttfb_ms=$clean[0].ttfb_ms
        fifth_ttfb_ms=if ($clean.Count -ge 5) { $clean[4].ttfb_ms } else { $null }
        litespeed_cache_values=@($clean | ForEach-Object { $_.headers['x-litespeed-cache'] } | Where-Object { $_ }) | Select-Object -Unique
        cache_control_values=@($clean | ForEach-Object { $_.headers['cache-control'] } | Where-Object { $_ }) | Select-Object -Unique
        set_cookie_count=@($clean | Where-Object { $_.headers['set-cookie'] }).Count
        remote_ips=@($clean | ForEach-Object { $_.remote_ip } | Where-Object { $_ }) | Select-Object -Unique
      }
    }
  }
  $all += [ordered]@{name=$target.name;url=$target.url;kind=$target.kind;summary=$summary;runs=$targetRuns}
}

$report = [ordered]@{
  stage='P0_CACHE_TTFB_ROOT_CAUSE_DIAGNOSIS'
  generated_utc=(Get-Date).ToUniversalTime().ToString('o')
  request_file=$requestFile
  runner=[ordered]@{name=$env:RUNNER_NAME;os=$env:RUNNER_OS;http_proxy=$env:HTTP_PROXY;https_proxy=$env:HTTPS_PROXY;no_proxy=$env:NO_PROXY}
  results=$all
}
$reportPath = Join-Path $outDir 'p0-cache-ttfb-summary.json'
$report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $reportPath -Encoding UTF8
Write-Host "P0_SUMMARY=$reportPath"
