param(
  [Parameter(Mandatory=$true)] [string]$ConfigPath
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Normalize([AllowNull()]$v) { if ($null -eq $v) { return '' }; return [string]$v }
function Find-Meta($Product,[string]$Key) { return @($Product.meta_data | Where-Object { [string]$_.key -eq $Key }) }

if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
$config = Get-Content -Raw -LiteralPath $ConfigPath -Encoding UTF8 | ConvertFrom-Json
$productId = [int]$config.product_id
if ($productId -le 0) { throw 'product_id must be positive' }
if ($null -eq $config.patch) { throw 'patch is required' }

$allowed = @('_yoast_wpseo_title','_yoast_wpseo_metadesc','_yoast_wpseo_focuskw')
$patchProps = @($config.patch.PSObject.Properties)
if ($patchProps.Count -eq 0) { throw 'patch is empty' }
foreach ($p in $patchProps) {
  if ($p.Name -notin $allowed) { throw "Unsupported Yoast key '$($p.Name)'" }
  if ([string]::IsNullOrWhiteSpace((Normalize $p.Value))) { throw "Yoast key '$($p.Name)' cannot be blank" }
}

foreach ($name in @('WP_BASE_URL','WP_USERNAME','WP_APP_PASSWORD')) {
  if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($name))) { throw "Missing $name" }
}
$base = $env:WP_BASE_URL.TrimEnd('/')
$pass = $env:WP_APP_PASSWORD -replace '\s',''
$auth = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$($env:WP_USERNAME):$pass"))
$headers = @{ Authorization="Basic $auth"; Accept='application/json'; 'User-Agent'='k20-yoast-meta-patch/1.0' }
$uri = "$base/wp-json/wc/v3/products/$productId"

function Get-Product { return Invoke-RestMethod -Method Get -Uri $uri -Headers $headers -TimeoutSec 120 }
function Put-Meta([object[]]$MetaItems) {
  $body = @{ meta_data = $MetaItems } | ConvertTo-Json -Depth 12 -Compress
  return Invoke-RestMethod -Method Put -Uri $uri -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 120
}

$before = Get-Product
$beforeSeo = @($before.meta_data | Where-Object { [string]$_.key -match '^_yoast_wpseo_' })
$beforeByKey = @{}
foreach ($item in $beforeSeo) { $beforeByKey[[string]$item.key] = [ordered]@{ id=[int]$item.id; value=$item.value } }

$updates = @()
$rollback = @()
foreach ($prop in $patchProps) {
  $matches = Find-Meta $before $prop.Name
  if ($matches.Count -gt 1) { throw "Duplicate meta key '$($prop.Name)' on product $productId" }
  if ($matches.Count -eq 1) {
    $updates += [ordered]@{ id=[int]$matches[0].id; key=$prop.Name; value=[string]$prop.Value }
    $rollback += [ordered]@{ id=[int]$matches[0].id; key=$prop.Name; value=$matches[0].value }
  } else {
    $updates += [ordered]@{ key=$prop.Name; value=[string]$prop.Value }
    $rollback += [ordered]@{ key=$prop.Name; value='' }
  }
}

Write-Host ('YOAST_BEFORE=' + (([ordered]@{ product_id=$before.id; name=$before.name; selected=@($patchProps | ForEach-Object { $k=$_.Name; [ordered]@{ key=$k; value=if($beforeByKey.ContainsKey($k)){$beforeByKey[$k].value}else{$null} } }) }) | ConvertTo-Json -Depth 10 -Compress))

try {
  $null = Put-Meta $updates
  $after = Get-Product
  foreach ($prop in $patchProps) {
    $matches = Find-Meta $after $prop.Name
    if ($matches.Count -ne 1) { throw "Readback count for '$($prop.Name)' is $($matches.Count), expected 1" }
    if ((Normalize $matches[0].value) -ne (Normalize $prop.Value)) { throw "Readback mismatch for '$($prop.Name)'" }
  }

  # Verify that pre-existing Yoast keys outside the requested patch stayed unchanged.
  $patchedKeys = @($patchProps | ForEach-Object { $_.Name })
  foreach ($entry in $beforeByKey.GetEnumerator()) {
    if ($entry.Key -in $patchedKeys) { continue }
    $afterMatch = Find-Meta $after $entry.Key
    if ($afterMatch.Count -ne 1) { throw "Unrelated Yoast key '$($entry.Key)' count changed" }
    if ((Normalize $afterMatch[0].value) -ne (Normalize $entry.Value.value)) { throw "Unrelated Yoast key '$($entry.Key)' changed" }
  }

  $selectedAfter = @($patchProps | ForEach-Object { $k=$_.Name; $m=(Find-Meta $after $k)[0]; [ordered]@{ id=[int]$m.id; key=$k; value=$m.value } })
  Write-Host ('YOAST_AFTER=' + (([ordered]@{ product_id=$after.id; selected=$selectedAfter }) | ConvertTo-Json -Depth 10 -Compress))
  Write-Host "YOAST_PATCH_OK=$productId"
} catch {
  $err = $_.Exception.Message
  Write-Host "YOAST_PATCH_OR_VERIFY_FAILED=$err"
  try {
    $current = Get-Product
    $rollbackPayload = @()
    foreach ($r in $rollback) {
      if ($r.id) {
        $rollbackPayload += [ordered]@{ id=[int]$r.id; key=$r.key; value=$r.value }
      } else {
        $created = Find-Meta $current $r.key
        if ($created.Count -eq 1) { $rollbackPayload += [ordered]@{ id=[int]$created[0].id; key=$r.key; value='' } }
      }
    }
    if ($rollbackPayload.Count -gt 0) { $null = Put-Meta $rollbackPayload }
    $restored = Get-Product
    foreach ($r in $rollback) {
      $m = Find-Meta $restored $r.key
      if ($m.Count -ne 1 -or (Normalize $m[0].value) -ne (Normalize $r.value)) { throw "Rollback verification failed for '$($r.key)'" }
    }
    Write-Host "YOAST_ROLLBACK_OK=$productId"
  } catch {
    Write-Host "YOAST_ROLLBACK_FAILED=$($_.Exception.Message)"
    throw "Yoast patch failed ('$err') and rollback verification failed"
  }
  throw "Yoast patch failed and was rolled back safely: $err"
}
