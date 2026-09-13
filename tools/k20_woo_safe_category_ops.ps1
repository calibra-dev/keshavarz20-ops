param(
  [Parameter(Mandatory=$true)] [string]$ConfigPath
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Normalize([AllowNull()]$v) { if ($null -eq $v) { return '' }; return [string]$v }
function Write-JsonLine([string]$label,$value) { Write-Host ("{0}={1}" -f $label,($value | ConvertTo-Json -Depth 20 -Compress)) }

if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
$config = Get-Content -Raw -LiteralPath $ConfigPath -Encoding UTF8 | ConvertFrom-Json
$mode = Normalize $config.mode
if ($mode -notin @('read','patch')) { throw "Unsupported mode '$mode'" }
foreach ($name in @('WP_BASE_URL','WP_USERNAME','WP_APP_PASSWORD')) {
  if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($name))) { throw "Missing $name" }
}

$base = $env:WP_BASE_URL.TrimEnd('/')
$pass = $env:WP_APP_PASSWORD -replace '\s',''
$auth = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$($env:WP_USERNAME):$pass"))
$headers = @{ Authorization="Basic $auth"; Accept='application/json'; 'User-Agent'='k20-category-safe-ops/1.0' }

function Invoke-Woo([string]$Method,[string]$Path,[AllowNull()]$Body=$null) {
  $uri = "$base/wp-json/wc/v3/$Path"
  if ($Method -eq 'GET') { return Invoke-RestMethod -Method Get -Uri $uri -Headers $headers -TimeoutSec 120 }
  $json = $Body | ConvertTo-Json -Depth 20 -Compress
  return Invoke-RestMethod -Method Put -Uri $uri -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $json -TimeoutSec 120
}

function Resolve-Category($cfg) {
  if ($cfg.category_id) { return Invoke-Woo 'GET' ("products/categories/{0}" -f [int]$cfg.category_id) }
  $slug = Normalize $cfg.slug
  if ([string]::IsNullOrWhiteSpace($slug)) { throw 'category_id or slug required' }
  $encoded = [Uri]::EscapeDataString($slug)
  $response = Invoke-Woo 'GET' "products/categories?slug=$encoded&per_page=100"
  $items = @($response)
  if ($items.Count -ne 1) {
    Write-JsonLine 'CATEGORY_CANDIDATES' @($items | ForEach-Object { [ordered]@{id=$_.id;name=$_.name;slug=$_.slug;parent=$_.parent;count=$_.count} })
    throw "Slug '$slug' returned $($items.Count) categories; refusing ambiguous target"
  }
  return $items[0]
}

function Summary($c) {
  return [ordered]@{
    id=$c.id; name=$c.name; slug=$c.slug; parent=$c.parent; count=$c.count; display=$c.display;
    description=(Normalize $c.description); description_length=(Normalize $c.description).Length;
    image=$c.image; menu_order=$c.menu_order
  }
}

$category = Resolve-Category $config
$before = Invoke-Woo 'GET' ("products/categories/{0}" -f $category.id)
Write-JsonLine 'CATEGORY_BEFORE' (Summary $before)

if ($mode -eq 'read') {
  Write-Host "CATEGORY_READ_OK=$($before.id)"
  exit 0
}

if ($null -eq $config.patch) { throw 'patch is required' }
$allowed = @('name','description','display','menu_order')
$patch = [ordered]@{}
foreach ($p in $config.patch.PSObject.Properties) {
  if ($p.Name -notin $allowed) { throw "Unsupported category field '$($p.Name)'" }
  $patch[$p.Name] = $p.Value
}
if ($patch.Count -eq 0) { throw 'patch is empty' }
$rollback = [ordered]@{}
foreach ($k in $patch.Keys) { $rollback[$k] = $before.$k }

try {
  $null = Invoke-Woo 'PUT' ("products/categories/{0}" -f $before.id) $patch
  $after = Invoke-Woo 'GET' ("products/categories/{0}" -f $before.id)
  foreach ($k in $patch.Keys) {
    if ($k -eq 'description' -and $config.verify_contains) {
      foreach ($marker in @($config.verify_contains)) {
        if ((Normalize $after.description).IndexOf((Normalize $marker),[StringComparison]::Ordinal) -lt 0) { throw "Missing verification marker '$marker'" }
      }
    } elseif ((Normalize $after.$k) -ne (Normalize $patch[$k])) {
      throw "Readback mismatch for '$k'"
    }
  }
  Write-JsonLine 'CATEGORY_AFTER' (Summary $after)
  Write-Host "CATEGORY_PATCH_OK=$($after.id)"
} catch {
  $err = $_.Exception.Message
  Write-Host "CATEGORY_PATCH_OR_VERIFY_FAILED=$err"
  try {
    $null = Invoke-Woo 'PUT' ("products/categories/{0}" -f $before.id) $rollback
    $restored = Invoke-Woo 'GET' ("products/categories/{0}" -f $before.id)
    foreach ($k in $rollback.Keys) {
      if ((Normalize $restored.$k) -ne (Normalize $rollback[$k])) { throw "Rollback verification failed for '$k'" }
    }
    Write-Host "CATEGORY_ROLLBACK_OK=$($before.id)"
  } catch {
    Write-Host "CATEGORY_ROLLBACK_FAILED=$($_.Exception.Message)"
    throw "Category patch failed ('$err') and rollback failed"
  }
  throw "Category patch failed and rolled back safely: $err"
}
