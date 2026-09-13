param(
  [string]$RequestPath = "audit-requests/k20-raw-woo-audit.json",
  [string]$OutputDir = ""
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

if ([string]::IsNullOrWhiteSpace($env:WP_BASE_URL) -or
    [string]::IsNullOrWhiteSpace($env:WP_USERNAME) -or
    [string]::IsNullOrWhiteSpace($env:WP_APP_PASSWORD)) {
  throw 'Required WordPress secrets are missing.'
}

if (-not [IO.Path]::IsPathRooted($RequestPath)) {
  $RequestPath = Join-Path $env:GITHUB_WORKSPACE $RequestPath
}
if (-not (Test-Path $RequestPath)) { throw "Request file not found: $RequestPath" }
$request = Get-Content -Raw -Encoding UTF8 $RequestPath | ConvertFrom-Json

if ([string]::IsNullOrWhiteSpace($OutputDir)) {
  $OutputDir = Join-Path $env:RUNNER_TEMP 'k20-raw-woo-audit'
}
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$base = $env:WP_BASE_URL.TrimEnd('/')
$pair = "{0}:{1}" -f $env:WP_USERNAME, $env:WP_APP_PASSWORD
$token = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($pair))
$headers = @{ Authorization = "Basic $token"; Accept = 'application/json' }

function Invoke-K20WooGet([string]$relative) {
  $uri = "$base/wp-json/wc/v3/$relative"
  $last = $null
  for ($attempt = 1; $attempt -le 2; $attempt++) {
    try {
      Write-Host "GET $relative (attempt $attempt/2)"
      return Invoke-RestMethod -Uri $uri -Method Get -Headers $headers -TimeoutSec 60
    } catch {
      $last = $_
      if ($attempt -lt 2) { Start-Sleep -Seconds 2 }
    }
  }
  throw $last
}

function Get-RelevantMeta($p) {
  $rows = @()
  foreach ($m in @($p.meta_data)) {
    $key = [string]$m.key
    if ($key -match '(?i)brand|gtin|mpn|ean|isbn|upc|manufacturer') {
      $rows += [ordered]@{ id = $m.id; key = $key; value = $m.value }
    }
  }
  return @($rows)
}

function Get-ProductAudit($p) {
  if ($null -eq $p) { return $null }
  $brands = @()
  if ($p.PSObject.Properties.Name -contains 'brands') {
    $brands = @($p.brands | ForEach-Object { [ordered]@{ id = $_.id; name = $_.name; slug = $_.slug } })
  }
  return [ordered]@{
    id = $p.id
    name = $p.name
    slug = $p.slug
    permalink = $p.permalink
    type = $p.type
    status = $p.status
    catalog_visibility = $p.catalog_visibility
    regular_price = [string]$p.regular_price
    sale_price = [string]$p.sale_price
    price = [string]$p.price
    sku = [string]$p.sku
    manage_stock = $p.manage_stock
    stock_quantity = $p.stock_quantity
    stock_status = $p.stock_status
    backorders = $p.backorders
    purchasable = $p.purchasable
    categories = @($p.categories | ForEach-Object { [ordered]@{ id = $_.id; name = $_.name; slug = $_.slug } })
    tags = @($p.tags | ForEach-Object { [ordered]@{ id = $_.id; name = $_.name; slug = $_.slug } })
    brands = @($brands)
    attributes = @($p.attributes | ForEach-Object {
      [ordered]@{
        id = $_.id; name = $_.name; position = $_.position
        visible = $_.visible; variation = $_.variation; options = @($_.options)
      }
    })
    relevant_meta = @(Get-RelevantMeta $p)
    average_rating = [string]$p.average_rating
    rating_count = $p.rating_count
    date_created_gmt = $p.date_created_gmt
    date_modified_gmt = $p.date_modified_gmt
  }
}

function Get-ProductSearchText($p) {
  $catText = (@($p.categories | ForEach-Object { $_.name }) -join ' ')
  $attrText = (@($p.attributes | ForEach-Object { "$($_.name) $(@($_.options) -join ' ')" }) -join ' ')
  $brandText = ''
  if ($p.PSObject.Properties.Name -contains 'brands') {
    $brandText = (@($p.brands | ForEach-Object { $_.name }) -join ' ')
  }
  $metaText = (@(Get-RelevantMeta $p | ForEach-Object { "$($_.key) $($_.value)" }) -join ' ')
  return "$($p.name) $($p.slug) $catText $attrText $brandText $metaText $($p.short_description) $($p.description)"
}

$mowjRegex = '\u0645\u0648\u062C'
$threadedRegex = '\u0646\u062E\u062F\u0627\u0631'
$misterRegex = '\u0645\u0647[\s\u200C-]*\u067E\u0627\u0634'

function Test-UnpricedMowj($p) {
  $text = Get-ProductSearchText $p
  $emptyPrice = [string]::IsNullOrWhiteSpace([string]$p.price) -and
                [string]::IsNullOrWhiteSpace([string]$p.regular_price) -and
                [string]::IsNullOrWhiteSpace([string]$p.sale_price)
  $looksMowj = ($text -match $mowjRegex) -and (($text -match $threadedRegex) -or ($text -match $misterRegex))
  return ($emptyPrice -and $looksMowj)
}

$fixed = @()
foreach ($id in @($request.fixed_product_ids)) {
  $p = Invoke-K20WooGet "products/$id`?context=edit"
  $audit = Get-ProductAudit $p
  $fixed += $audit
  $audit | ConvertTo-Json -Depth 20 | Set-Content -Encoding UTF8 (Join-Path $OutputDir "product-$id.json")
  Write-Host "FIXED id=$($audit.id) price='$($audit.price)' regular='$($audit.regular_price)' sale='$($audit.sale_price)' sku='$($audit.sku)' stock='$($audit.stock_status)' rating_count='$($audit.rating_count)' avg='$($audit.average_rating)'"
}

# Build Persian search terms from Unicode code points so Windows PowerShell 5.1 source encoding cannot corrupt them.
$mowjTerm = -join @([char]0x0645,[char]0x0648,[char]0x062C)
$threadedTerm = -join @([char]0x0646,[char]0x062E,[char]0x062F,[char]0x0627,[char]0x0631)
$misterTerm = -join @([char]0x0645,[char]0x0647,[char]0x0020,[char]0x067E,[char]0x0627,[char]0x0634)

$mowjPool = @{}
foreach ($term in @($mowjTerm,$threadedTerm,$misterTerm)) {
  $encoded = [Uri]::EscapeDataString($term)
  try {
    foreach ($p in @(Invoke-K20WooGet "products?search=$encoded&per_page=100&status=any&context=edit")) {
      $mowjPool[[string]$p.id] = $p
    }
  } catch {
    Write-Warning "Targeted product search failed; full catalog scan will be used. $($_.Exception.Message)"
  }
}

$mowjCandidates = @($mowjPool.Values | Where-Object { Test-UnpricedMowj $_ })
if ($mowjCandidates.Count -eq 0) {
  Write-Host 'No proven Mowj candidate from targeted search; scanning Woo catalog.'
  for ($page = 1; $page -le 20; $page++) {
    $rows = @(Invoke-K20WooGet "products?per_page=100&page=$page&status=any&context=edit&orderby=id&order=desc")
    if ($rows.Count -eq 0) { break }
    foreach ($p in $rows) { $mowjPool[[string]$p.id] = $p }
    if ($rows.Count -lt 100) { break }
  }
  $mowjCandidates = @($mowjPool.Values | Where-Object { Test-UnpricedMowj $_ })
}

$mowj = $null
$mowjAudit = $null
$mowjStatus = 'NOT_FOUND'
if ($mowjCandidates.Count -gt 0) {
  $mowj = $mowjCandidates | Sort-Object id -Descending | Select-Object -First 1
  $mowjAudit = Get-ProductAudit $mowj
  $mowjStatus = 'CONFIRMED'
  $mowjAudit | ConvertTo-Json -Depth 20 | Set-Content -Encoding UTF8 (Join-Path $OutputDir "mowj-unpriced-$($mowj.id).json")
  Write-Host "MOWJ_OK id=$($mowj.id) price='$($mowj.price)' regular='$($mowj.regular_price)' sale='$($mowj.sale_price)' stock='$($mowj.stock_status)' purchasable='$($mowj.purchasable)'"
} else {
  Write-Warning 'No real unpriced Mowj threaded/mister product was proven after full Woo catalog scan.'
}

$approvedReviews = @()
try {
  $approvedReviews = @(Invoke-K20WooGet 'products/reviews?status=approved&per_page=100&order=desc')
} catch {
  Write-Warning "Review list query failed; falling back to rated-product discovery. $($_.Exception.Message)"
}

$reviewProduct = $null
$productReviews = @()
if ($approvedReviews.Count -gt 0) {
  foreach ($r in $approvedReviews) {
    if ([string]$r.status -ne 'approved') { continue }
    try {
      $candidate = Invoke-K20WooGet "products/$($r.product_id)`?context=edit"
      $reviewsForProduct = @($approvedReviews | Where-Object { $_.product_id -eq $candidate.id -and $_.status -eq 'approved' })
      if ($reviewsForProduct.Count -gt 0) {
        $reviewProduct = $candidate
        $productReviews = $reviewsForProduct
        break
      }
    } catch { }
  }
}

if ($null -eq $reviewProduct) {
  for ($page = 1; $page -le 20 -and $null -eq $reviewProduct; $page++) {
    $rows = @(Invoke-K20WooGet "products?per_page=100&page=$page&status=any&context=edit&orderby=id&order=desc")
    if ($rows.Count -eq 0) { break }
    foreach ($p in $rows) {
      if ([int]$p.rating_count -le 0) { continue }
      try {
        $rv = @(Invoke-K20WooGet "products/reviews?product=$($p.id)&status=approved&per_page=100")
        if ($rv.Count -gt 0) {
          $reviewProduct = $p
          $productReviews = $rv
          break
        }
      } catch { }
    }
    if ($rows.Count -lt 100) { break }
  }
}

$reviewProductAudit = $null
$reviewEvidence = @()
$reviewStatus = 'NOT_FOUND'
if ($null -ne $reviewProduct) {
  $reviewStatus = 'CONFIRMED'
  $reviewProductAudit = Get-ProductAudit $reviewProduct
  $reviewProductAudit | ConvertTo-Json -Depth 20 | Set-Content -Encoding UTF8 (Join-Path $OutputDir "review-product-$($reviewProduct.id).json")
  $reviewEvidence = @($productReviews | ForEach-Object {
    [ordered]@{
      id = $_.id
      product_id = $_.product_id
      status = $_.status
      rating = $_.rating
      verified = $_.verified
      date_created_gmt = $_.date_created_gmt
    }
  })
  $reviewEvidence | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 (Join-Path $OutputDir "approved-reviews-$($reviewProduct.id).json")
  Write-Host "REVIEW_OK product_id=$($reviewProduct.id) woo_rating_count='$($reviewProduct.rating_count)' avg='$($reviewProduct.average_rating)' approved_reviews_in_sample=$($reviewEvidence.Count)"
} else {
  Write-Warning 'No product with an approved WooCommerce review was proven.'
}

$summary = [ordered]@{
  audit = 'k20-raw-woo-product-audit'
  generated_at_utc = [DateTime]::UtcNow.ToString('o')
  repository = $env:GITHUB_REPOSITORY
  workflow = $env:GITHUB_WORKFLOW
  run_id = $env:GITHUB_RUN_ID
  run_attempt = $env:GITHUB_RUN_ATTEMPT
  sha = $env:GITHUB_SHA
  runner_name = $env:RUNNER_NAME
  route = 'GitHub Actions -> self-hosted Windows Runner -> WooCommerce REST API /wp-json/wc/v3'
  write_performed = $false
  fixed_products = @($fixed)
  mowj_discovery_status = $mowjStatus
  selected_mowj_unpriced = $mowjAudit
  review_discovery_status = $reviewStatus
  selected_review_product = $reviewProductAudit
  approved_review_count_in_artifact = $reviewEvidence.Count
  approved_reviews = @($reviewEvidence)
}
$summary | ConvertTo-Json -Depth 30 | Set-Content -Encoding UTF8 (Join-Path $OutputDir 'summary.json')
Write-Host "AUDIT_OK fixed=$($fixed.Count) mowj_status=$mowjStatus review_status=$reviewStatus"
