param(
  [Parameter(Mandatory=$true)] [string]$ConfigPath
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Write-JsonLine {
  param([string]$Label, $Value)
  $json = $Value | ConvertTo-Json -Depth 20 -Compress
  Write-Host ("{0}={1}" -f $Label, $json)
}

function Get-TextHash {
  param([AllowNull()][string]$Text)
  if ($null -eq $Text) { $Text = '' }
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try {
    $bytes = [Text.Encoding]::UTF8.GetBytes($Text)
    return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()
  } finally {
    $sha.Dispose()
  }
}

function Normalize-Text {
  param([AllowNull()]$Value)
  if ($null -eq $Value) { return '' }
  return [string]$Value
}

if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
if ([string]::IsNullOrWhiteSpace($env:WP_BASE_URL)) { throw 'Missing WP_BASE_URL' }
if ([string]::IsNullOrWhiteSpace($env:WP_USERNAME)) { throw 'Missing WP_USERNAME' }
if ([string]::IsNullOrWhiteSpace($env:WP_APP_PASSWORD)) { throw 'Missing WP_APP_PASSWORD' }

$config = Get-Content -Raw -LiteralPath $ConfigPath -Encoding UTF8 | ConvertFrom-Json
$mode = Normalize-Text $config.mode
if ($mode -notin @('read','patch')) { throw "Unsupported mode '$mode'. Allowed: read, patch" }

$baseUrl = $env:WP_BASE_URL.TrimEnd('/')
$username = $env:WP_USERNAME
$appPassword = $env:WP_APP_PASSWORD -replace '\s',''
$pair = "${username}:${appPassword}"
$token = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($pair))
$headers = @{ Authorization = "Basic $token"; Accept = 'application/json' }

function Invoke-Woo {
  param(
    [Parameter(Mandatory=$true)][ValidateSet('Get','Put')][string]$Method,
    [Parameter(Mandatory=$true)][string]$Path,
    [AllowNull()][object]$Body = $null
  )
  $uri = "$baseUrl/wp-json/wc/v3/$Path"
  if ($Method -eq 'Get') {
    return Invoke-RestMethod -Method Get -Uri $uri -Headers $headers -TimeoutSec 120
  }
  $bodyJson = $Body | ConvertTo-Json -Depth 30
  return Invoke-RestMethod -Method Put -Uri $uri -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $bodyJson -TimeoutSec 120
}

function Resolve-Product {
  param($Cfg)

  if ($Cfg.product_id) {
    return Invoke-Woo -Method Get -Path ("products/{0}" -f [int]$Cfg.product_id)
  }

  $slug = Normalize-Text $Cfg.slug
  if (-not [string]::IsNullOrWhiteSpace($slug)) {
    $encodedSlug = [Uri]::EscapeDataString($slug)
    $response = Invoke-Woo -Method Get -Path "products?slug=$encodedSlug&per_page=20&status=any"
    $items = @($response)
    if ($items.Count -ne 1) {
      $candidates = @($items | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; slug=$_.slug; permalink=$_.permalink; status=$_.status } })
      Write-JsonLine -Label 'PRODUCT_CANDIDATES' -Value $candidates
      throw "Slug '$slug' returned $($items.Count) products; refusing non-exact target"
    }
    return $items[0]
  }

  $search = Normalize-Text $Cfg.search
  $expectedPath = Normalize-Text $Cfg.expected_permalink_path
  if ([string]::IsNullOrWhiteSpace($search) -or [string]::IsNullOrWhiteSpace($expectedPath)) {
    throw 'Safe resolution requires product_id, slug, or search together with expected_permalink_path'
  }

  $encoded = [Uri]::EscapeDataString($search)
  $response = Invoke-Woo -Method Get -Path "products?search=$encoded&per_page=50&status=any"
  $items = @($response)
  $expectedPath = $expectedPath.TrimEnd('/')
  $exact = @($items | Where-Object {
    try { ([Uri]$_.permalink).AbsolutePath.TrimEnd('/') -eq $expectedPath } catch { $false }
  })
  if ($exact.Count -eq 1) { return $exact[0] }
  $candidates = @($items | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; slug=$_.slug; permalink=$_.permalink; status=$_.status } })
  Write-JsonLine -Label 'PRODUCT_CANDIDATES' -Value $candidates
  throw "Search did not resolve exactly to expected_permalink_path '$expectedPath'"
}

function Get-ProductSummary {
  param($Product)
  $categorySummary = @($Product.categories | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; slug=$_.slug } })
  $tagSummary = @($Product.tags | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; slug=$_.slug } })
  $attributeSummary = @($Product.attributes | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; position=$_.position; visible=$_.visible; variation=$_.variation; options=@($_.options) } })
  $imageSummary = @($Product.images | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; alt=$_.alt; src=$_.src } })
  return [ordered]@{
    id=$Product.id; name=$Product.name; slug=$Product.slug; permalink=$Product.permalink; status=$Product.status; type=$Product.type;
    catalog_visibility=$Product.catalog_visibility; sku=$Product.sku; price=$Product.price; regular_price=$Product.regular_price;
    sale_price=$Product.sale_price; stock_status=$Product.stock_status; manage_stock=$Product.manage_stock; stock_quantity=$Product.stock_quantity;
    featured=$Product.featured; description_length=(Normalize-Text $Product.description).Length; description_sha256=Get-TextHash (Normalize-Text $Product.description);
    short_description_length=(Normalize-Text $Product.short_description).Length; short_description_sha256=Get-TextHash (Normalize-Text $Product.short_description);
    categories=$categorySummary; tags=$tagSummary; attributes=$attributeSummary; images=$imageSummary; date_modified_gmt=$Product.date_modified_gmt
  }
}

function Test-PatchedField {
  param([string]$Field,[AllowNull()]$Expected,[AllowNull()]$Actual,$VerifyContains)
  $expectedText = Normalize-Text $Expected
  $actualText = Normalize-Text $Actual
  if ($VerifyContains -and $VerifyContains.PSObject.Properties.Name -contains $Field) {
    $markers = @($VerifyContains.$Field)
    if ($markers.Count -eq 0) { throw "verify_contains.$Field is empty" }
    foreach ($marker in $markers) {
      $markerText = Normalize-Text $marker
      if ([string]::IsNullOrWhiteSpace($markerText)) { throw "verify_contains.$Field contains an empty marker" }
      if ($actualText.IndexOf($markerText,[StringComparison]::Ordinal) -lt 0) { throw "Verification failed for '$Field': required marker not found: $markerText" }
    }
    return $true
  }
  if ($actualText -ne $expectedText) { throw "Verification failed for '$Field': readback differs from requested value and no verify_contains markers were supplied" }
  return $true
}

$product = Resolve-Product -Cfg $config
$before = Invoke-Woo -Method Get -Path ("products/{0}" -f $product.id)
Write-JsonLine -Label 'PRODUCT_BEFORE' -Value (Get-ProductSummary $before)

if ($mode -eq 'read') {
  Write-JsonLine -Label 'PRODUCT_EDITORIAL' -Value ([ordered]@{ id=$before.id; name=$before.name; slug=$before.slug; permalink=$before.permalink; description=$before.description; short_description=$before.short_description; categories=@($before.categories); tags=@($before.tags); attributes=@($before.attributes); images=@($before.images) })
  Write-Host ("READ_OK={0}" -f $before.id)
  exit 0
}

$allowedFields = @('name','description','short_description')
$patch = [ordered]@{}
if ($null -eq $config.patch) { throw 'patch mode requires config.patch' }
foreach ($prop in $config.patch.PSObject.Properties) {
  if ($prop.Name -notin $allowedFields) { throw "Field '$($prop.Name)' is not allowed by safe product patch. Allowed: $($allowedFields -join ', ')" }
  $patch[$prop.Name] = $prop.Value
}
if ($patch.Count -eq 0) { throw 'Patch is empty' }

$rollback = [ordered]@{}
foreach ($field in $patch.Keys) { $rollback[$field] = $before.$field }

try {
  $null = Invoke-Woo -Method Put -Path ("products/{0}" -f $before.id) -Body $patch
  $after = Invoke-Woo -Method Get -Path ("products/{0}" -f $before.id)
  foreach ($field in $patch.Keys) { $null = Test-PatchedField -Field $field -Expected $patch[$field] -Actual $after.$field -VerifyContains $config.verify_contains }
  Write-JsonLine -Label 'PRODUCT_AFTER' -Value (Get-ProductSummary $after)
  Write-JsonLine -Label 'PATCHED_FIELDS' -Value @($patch.Keys)
  Write-Host ("PATCH_OK={0}" -f $after.id)
} catch {
  $originalError = $_.Exception.Message
  Write-Host "PATCH_OR_VERIFY_FAILED=$originalError"
  try {
    $null = Invoke-Woo -Method Put -Path ("products/{0}" -f $before.id) -Body $rollback
    $restored = Invoke-Woo -Method Get -Path ("products/{0}" -f $before.id)
    foreach ($field in $rollback.Keys) {
      if ((Normalize-Text $restored.$field) -ne (Normalize-Text $rollback[$field])) { throw "Rollback verification failed for '$field'" }
    }
    Write-Host ("ROLLBACK_OK={0}" -f $before.id)
  } catch {
    Write-Host ("ROLLBACK_FAILED={0}" -f $_.Exception.Message)
    throw "Patch failed ('$originalError') and rollback failed. Manual verification required."
  }
  throw "Patch failed and was rolled back safely: $originalError"
}
