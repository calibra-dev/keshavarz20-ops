$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$expected = @(136496,136494,136492,136491,136489,136487,136484,136480,136478,136475,136472,136470,136467,136464,136462,136460,136458,136456,136454,136451,136449,136446,136444,136441,136436,136433,136430,136427,136425,136416,136411,136408,136403,136401,136399,136394,136391,136389,136386,136384,136382,136380,137326,137324,137322,137320,137318,137316,137314,136374)
$protected = @('id','title','slug','status','url','featured_media','category_ids','tag_ids','sku','regular_price','sale_price','stock_status','manage_stock','stock_quantity')
$allowed = @('excerpt','content','yoast_title','yoast_metadesc','yoast_focuskw')

$base = if ($env:WP_BASE_URL) { $env:WP_BASE_URL.TrimEnd('/') } else { 'https://keshavarz20.com' }
$user = $env:WP_USERNAME
$pass = $env:WP_APP_PASSWORD
if ([string]::IsNullOrWhiteSpace($user) -or [string]::IsNullOrWhiteSpace($pass)) { throw 'Missing WP_USERNAME/WP_APP_PASSWORD GitHub secrets' }
$auth = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$user`:$pass"))
$headers = @{ Authorization = "Basic $auth"; Accept = 'application/json'; 'Content-Type' = 'application/json; charset=utf-8'; 'User-Agent' = 'keshavarz20-b19-exact-queue/1.0' }
$endpoint = "$base/wp-json/keshavarz20-ops/v2/execute"

function Invoke-Bridge([object]$Payload) {
    $json = $Payload | ConvertTo-Json -Depth 50 -Compress
    $bytes = [Text.Encoding]::UTF8.GetBytes($json)
    $last = $null
    for ($attempt=1; $attempt -le 3; $attempt++) {
        try { return Invoke-RestMethod -Uri $endpoint -Method Post -Headers $headers -Body $bytes -TimeoutSec 180 }
        catch { $last = $_; if ($attempt -lt 3) { Start-Sleep -Seconds (2 + 3*($attempt-1)) } }
    }
    throw $last
}

function Inspect-Product([int]$Id) {
    $r = Invoke-Bridge ([ordered]@{ mode='inspect'; resource='product'; id=$Id; query=@{}; changes=@{}; confirm=$false })
    if (-not $r.ok -or $null -eq $r.before) { throw "Inspect failed for $Id" }
    return $r.before
}

function Canon([object]$Value) {
    if ($null -eq $Value) { return 'null' }
    return ($Value | ConvertTo-Json -Depth 50 -Compress)
}

$files = @(Get-ChildItem -LiteralPath 'bridge-v3-queue' -Filter '0000-0-b19-apply-*-v1.json' | Sort-Object Name)
if ($files.Count -ne 50) { throw "Expected exactly 50 Batch19 apply files; found $($files.Count)" }
$requests = @()
foreach ($f in $files) { $requests += (Get-Content -LiteralPath $f.FullName -Raw -Encoding UTF8 | ConvertFrom-Json) }
$ids = @($requests | ForEach-Object { [int]$_.id })
if ((Canon $ids) -ne (Canon $expected)) { throw "Batch19 scope/order mismatch: $(Canon $ids)" }
if ((@($ids | Select-Object -Unique)).Count -ne 50) { throw 'Duplicate Batch19 IDs' }

foreach ($r in $requests) {
    if ($r.mode -ne 'apply' -or $r.resource -ne 'product' -or $r.confirm -ne $true) { throw "Unsafe request shape for $($r.id)" }
    $illegal = @($r.changes.PSObject.Properties.Name | Where-Object { $_ -notin $allowed })
    if ($illegal.Count -gt 0) { throw "Illegal changed fields for $($r.id): $($illegal -join ',')" }
}

$outDir = Join-Path $env:RUNNER_TEMP 'k20-b19-exact-readback'
New-Item -ItemType Directory -Path $outDir -Force | Out-Null
$report = [ordered]@{ scope='901-950'; expected=50; processed=0; passed=0; failed=0; complete_verified=$false; items=@() }

for ($i=0; $i -lt $requests.Count; $i++) {
    $r = $requests[$i]
    $pid = [int]$r.id
    $item = [ordered]@{ position=(901+$i); id=$pid; request_file=$files[$i].Name; ok=$false }
    try {
        $before = Inspect-Product $pid
        $baseline = [ordered]@{}
        foreach ($k in $protected) { $baseline[$k] = $before.$k }

        $already = $true
        foreach ($p in $r.changes.PSObject.Properties) {
            if ((Canon $before.($p.Name)) -ne (Canon $p.Value)) { $already = $false; break }
        }
        if (-not $already) {
            $applied = Invoke-Bridge $r
            if (-not $applied.ok) { throw "Apply failed for $pid: $(Canon $applied)" }
        }

        $after = Inspect-Product $pid
        $protectedChanges = [ordered]@{}
        foreach ($k in $protected) {
            if ((Canon $baseline[$k]) -ne (Canon $after.$k)) { $protectedChanges[$k] = [ordered]@{ before=$baseline[$k]; after=$after.$k } }
        }
        if ($after.status -ne 'draft') { $protectedChanges['status_expected_draft'] = [ordered]@{ before=$baseline['status']; after=$after.status } }

        $mismatches = [ordered]@{}
        foreach ($p in $r.changes.PSObject.Properties) {
            if ((Canon $after.($p.Name)) -ne (Canon $p.Value)) { $mismatches[$p.Name] = [ordered]@{ expected=$p.Value; actual=$after.($p.Name) } }
        }
        if ($protectedChanges.Count -gt 0 -or $mismatches.Count -gt 0) {
            throw "Readback mismatch for $pid protected=$(Canon $protectedChanges) desired=$(Canon $mismatches)"
        }

        $item.ok = $true
        $item['action'] = if ($already) { 'noop' } else { 'applied' }
        $item['protected_unchanged'] = $true
        $item['readback_match'] = $true
        $report.passed++
    }
    catch {
        $item['error'] = $_.Exception.Message
        $report.failed++
    }
    $report.processed++
    $report.items += [pscustomobject]$item
    Write-Host ("[{0:D2}/50] {1}: {2}" -f ($i+1),$pid,$(if($item.ok){'PASS'}else{'FAIL'}))
}

$report.complete_verified = ($report.processed -eq 50 -and $report.passed -eq 50 -and $report.failed -eq 0)
$reportPath = Join-Path $outDir 'report.json'
$report | ConvertTo-Json -Depth 60 | Set-Content -LiteralPath $reportPath -Encoding UTF8
Write-Host ("processed={0} passed={1} failed={2} complete_verified={3}" -f $report.processed,$report.passed,$report.failed,$report.complete_verified)
if (-not $report.complete_verified) { exit 1 }
