param(
  [Parameter(Mandatory=$true)] [string]$ConfigPath,
  [Parameter(Mandatory=$false)] [string]$ReportPath = ''
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Normalize-Text {
  param([AllowNull()]$Value)
  if ($null -eq $Value) { return '' }
  return [string]$Value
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

function Write-JsonLine {
  param([string]$Label, $Value)
  $json = $Value | ConvertTo-Json -Depth 40 -Compress
  Write-Host ("{0}={1}" -f $Label, $json)
}

if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
if ([string]::IsNullOrWhiteSpace($env:WP_BASE_URL)) { throw 'Missing WP_BASE_URL' }
if ([string]::IsNullOrWhiteSpace($env:WP_USERNAME)) { throw 'Missing WP_USERNAME' }
if ([string]::IsNullOrWhiteSpace($env:WP_APP_PASSWORD)) { throw 'Missing WP_APP_PASSWORD' }

$config = Get-Content -Raw -LiteralPath $ConfigPath -Encoding UTF8 | ConvertFrom-Json
$mode = (Normalize-Text $config.mode).Trim().ToLowerInvariant()
if ($mode -notin @('read','patch')) { throw "Unsupported mode '$mode'. Allowed: read, patch" }

$items = @($config.products)
if ($items.Count -ne 25) { throw "Batch scope must contain exactly 25 products; found $($items.Count)" }
$ids = @($items | ForEach-Object { [int]$_.id })
if (@($ids | Select-Object -Unique).Count -ne 25) { throw 'Duplicate product IDs in batch config' }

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
  $last = $null
  for ($attempt = 1; $attempt -le 3; $attempt++) {
    try {
      if ($Method -eq 'Get') {
        return Invoke-RestMethod -Method Get -Uri $uri -Headers $headers -TimeoutSec 120
      }
      $bodyJson = $Body | ConvertTo-Json -Depth 50
      return Invoke-RestMethod -Method Put -Uri $uri -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $bodyJson -TimeoutSec 120
    } catch {
      $last = $_
      if ($attempt -lt 3) { Start-Sleep -Seconds (2 * $attempt) }
    }
  }
  throw $last
}

function Get-ProductSummary {
  param($Product)
  return [ordered]@{
    id = [int]$Product.id
    name = Normalize-Text $Product.name
    slug = Normalize-Text $Product.slug
    permalink = Normalize-Text $Product.permalink
    status = Normalize-Text $Product.status
    sku = Normalize-Text $Product.sku
    price = Normalize-Text $Product.price
    regular_price = Normalize-Text $Product.regular_price
    sale_price = Normalize-Text $Product.sale_price
    stock_status = Normalize-Text $Product.stock_status
    manage_stock = $Product.manage_stock
    stock_quantity = $Product.stock_quantity
    description_length = (Normalize-Text $Product.description).Length
    description_sha256 = Get-TextHash (Normalize-Text $Product.description)
    short_description_length = (Normalize-Text $Product.short_description).Length
    short_description_sha256 = Get-TextHash (Normalize-Text $Product.short_description)
    categories = @($Product.categories | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; slug=$_.slug } })
    tags = @($Product.tags | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; slug=$_.slug } })
    attributes = @($Product.attributes | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; options=@($_.options) } })
    images = @($Product.images | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; alt=$_.alt; src=$_.src } })
    date_modified_gmt = $Product.date_modified_gmt
  }
}

$productsBefore = [ordered]@{}
$readResults = @()

# Read and validate all 25 targets before any write.
foreach ($cfg in $items) {
  $id = [int]$cfg.id
  $product = Invoke-Woo -Method Get -Path ("products/{0}" -f $id)
  $expectedName = Normalize-Text $cfg.expected_name
  if (-not [string]::IsNullOrWhiteSpace($expectedName) -and (Normalize-Text $product.name) -ne $expectedName) {
    throw "Product name mismatch for ID $id. Expected '$expectedName' but live name is '$($product.name)'"
  }
  $productsBefore[[string]$id] = $product
  $readResults += (Get-ProductSummary $product)
}

Write-JsonLine -Label 'BATCH_PREFLIGHT' -Value ([ordered]@{
  mode = $mode
  count = $readResults.Count
  ids = @($readResults | ForEach-Object { $_.id })
  names = @($readResults | ForEach-Object { [ordered]@{ id=$_.id; name=$_.name; sku=$_.sku } })
})

if ($mode -eq 'read') {
  foreach ($summary in $readResults) { Write-JsonLine -Label 'PRODUCT_READ' -Value $summary }
  $readReport = [ordered]@{ mode='read'; complete_verified=$true; processed=25; products=$readResults }
  if (-not [string]::IsNullOrWhiteSpace($ReportPath)) {
    $dir = Split-Path -Parent $ReportPath
    if (-not [string]::IsNullOrWhiteSpace($dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $readReport | ConvertTo-Json -Depth 50 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
  }
  Write-Host 'BATCH_READ_OK=25'
  exit 0
}

# Strict content QA before any write.
foreach ($cfg in $items) {
  $id = [int]$cfg.id
  $desc = Normalize-Text $cfg.description
  $short = Normalize-Text $cfg.short_description
  if ([string]::IsNullOrWhiteSpace($desc)) { throw "Empty description for product $id" }
  if ([string]::IsNullOrWhiteSpace($short)) { throw "Empty short_description for product $id" }
  if ($desc.Length -lt 3500) { throw "Description too short for product $id: $($desc.Length) chars" }
  if ($short.Length -lt 350) { throw "Short description too short for product $id: $($short.Length) chars" }
  if ($desc -match '(?i)<h1\b') { throw "H1 is not allowed inside product description for product $id" }
  if ($short -match '(?i)<h1\b') { throw "H1 is not allowed inside short description for product $id" }
  if ($desc -match '(?i)(?<![A-Za-z0-9])k20(?![A-Za-z0-9])') { throw "Visible/internal token k20 detected in description for product $id" }
  if ($short -match '(?i)(?<![A-Za-z0-9])k20(?![A-Za-z0-9])') { throw "Visible/internal token k20 detected in short description for product $id" }
  $faqCount = ([regex]::Matches($desc, '(?i)<details\b')).Count
  if ($faqCount -lt 15) { throw "Product $id has only $faqCount FAQ details; minimum is 15" }
}

# Preserve immutable/read-only fields for post-write guard checks.
$protectedFields = @('id','name','slug','status','sku','regular_price','sale_price','stock_status','manage_stock','stock_quantity','catalog_visibility','featured')
$baseline = [ordered]@{}
foreach ($cfg in $items) {
  $id = [int]$cfg.id
  $p = $productsBefore[[string]$id]
  $snap = [ordered]@{}
  foreach ($field in $protectedFields) { $snap[$field] = $p.$field }
  $snap['categories'] = @($p.categories | ForEach-Object { [int]$_.id })
  $snap['tags'] = @($p.tags | ForEach-Object { [int]$_.id })
  $baseline[[string]$id] = $snap
}

$updatedIds = New-Object System.Collections.Generic.List[int]
$results = @()
$failure = $null

try {
  foreach ($cfg in $items) {
    $id = [int]$cfg.id
    $patch = [ordered]@{
      description = Normalize-Text $cfg.description
      short_description = Normalize-Text $cfg.short_description
    }
    $null = Invoke-Woo -Method Put -Path ("products/{0}" -f $id) -Body $patch
    $updatedIds.Add($id)

    $after = Invoke-Woo -Method Get -Path ("products/{0}" -f $id)
    if ((Normalize-Text $after.description) -ne $patch.description) { throw "Description readback mismatch for product $id" }
    if ((Normalize-Text $after.short_description) -ne $patch.short_description) { throw "Short description readback mismatch for product $id" }

    $base = $baseline[[string]$id]
    foreach ($field in $protectedFields) {
      if ((Normalize-Text $after.$field) -ne (Normalize-Text $base[$field])) {
        throw "Protected field '$field' changed unexpectedly for product $id"
      }
    }
    $afterCategoryIds = @($after.categories | ForEach-Object { [int]$_.id })
    $afterTagIds = @($after.tags | ForEach-Object { [int]$_.id })
    if (($afterCategoryIds -join ',') -ne (@($base['categories']) -join ',')) { throw "Categories changed unexpectedly for product $id" }
    if (($afterTagIds -join ',') -ne (@($base['tags']) -join ',')) { throw "Tags changed unexpectedly for product $id" }

    $row = [ordered]@{
      id = $id
      name = Normalize-Text $after.name
      description_length = (Normalize-Text $after.description).Length
      description_sha256 = Get-TextHash (Normalize-Text $after.description)
      short_description_length = (Normalize-Text $after.short_description).Length
      short_description_sha256 = Get-TextHash (Normalize-Text $after.short_description)
      readback_match = $true
      protected_unchanged = $true
    }
    $results += $row
    Write-JsonLine -Label 'PATCH_PASS' -Value $row
  }
} catch {
  $failure = $_.Exception.Message
  Write-Host ("BATCH_PATCH_FAILURE={0}" -f $failure)
}

if ($null -ne $failure) {
  $rollbackFailures = @()
  foreach ($id in @($updatedIds | Sort-Object -Descending)) {
    try {
      $before = $productsBefore[[string]$id]
      $rollbackPatch = [ordered]@{
        description = Normalize-Text $before.description
        short_description = Normalize-Text $before.short_description
      }
      $null = Invoke-Woo -Method Put -Path ("products/{0}" -f $id) -Body $rollbackPatch
      $restored = Invoke-Woo -Method Get -Path ("products/{0}" -f $id)
      if ((Normalize-Text $restored.description) -ne $rollbackPatch.description -or (Normalize-Text $restored.short_description) -ne $rollbackPatch.short_description) {
        throw 'Rollback readback mismatch'
      }
      Write-Host ("ROLLBACK_OK={0}" -f $id)
    } catch {
      $rollbackFailures += [ordered]@{ id=$id; error=$_.Exception.Message }
      Write-Host ("ROLLBACK_FAILED={0}:{1}" -f $id,$_.Exception.Message)
    }
  }
  $failReport = [ordered]@{
    mode='patch'
    complete_verified=$false
    processed=$results.Count
    failure=$failure
    rollback_attempted=$updatedIds.Count
    rollback_failures=$rollbackFailures
    results=$results
  }
  if (-not [string]::IsNullOrWhiteSpace($ReportPath)) {
    $dir = Split-Path -Parent $ReportPath
    if (-not [string]::IsNullOrWhiteSpace($dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $failReport | ConvertTo-Json -Depth 50 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
  }
  if ($rollbackFailures.Count -gt 0) { throw "Patch failed and at least one rollback failed. Original error: $failure" }
  throw "Patch failed; all changed products were rolled back and verified. Original error: $failure"
}

$report = [ordered]@{
  mode='patch'
  complete_verified=($results.Count -eq 25)
  processed=$results.Count
  passed=$results.Count
  failed=0
  results=$results
}
if (-not [string]::IsNullOrWhiteSpace($ReportPath)) {
  $dir = Split-Path -Parent $ReportPath
  if (-not [string]::IsNullOrWhiteSpace($dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
  $report | ConvertTo-Json -Depth 50 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
}
Write-JsonLine -Label 'BATCH_PATCH_RESULT' -Value ([ordered]@{processed=$results.Count;passed=$results.Count;failed=0;complete_verified=($results.Count -eq 25)})
if ($results.Count -ne 25) { throw "Expected 25 verified patches; got $($results.Count)" }
Write-Host 'BATCH_PATCH_OK=25'
