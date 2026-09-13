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

function Invoke-K20WooRaw([string]$relative) {
  $uri = "$base/wp-json/wc/v3/$relative"
  $last = $null
  for ($attempt = 1; $attempt -le 2; $attempt++) {
    try {
      Write-Host "GET $relative (attempt $attempt/2)"
      $response = Invoke-WebRequest -UseBasicParsing -Uri $uri -Method Get -Headers $headers -TimeoutSec 60
      return [pscustomobject]@{
        Relative = $relative
        StatusCode = [int]$response.StatusCode
        Content = [string]$response.Content
      }
    } catch {
      $last = $_
      if ($attempt -lt 2) { Start-Sleep -Seconds 2 }
    }
  }
  throw $last
}

function Convert-K20Json([string]$content) {
  if ([string]::IsNullOrWhiteSpace($content)) { return $null }
  return ($content | ConvertFrom-Json)
}

function Convert-K20Array($value) {
  if ($null -eq $value) { return @() }
  if ($value -is [System.Array]) { return @($value) }
  return @($value)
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

function Save-K20RawProduct([int]$id, [string]$prefix) {
  $response = Invoke-K20WooRaw "products/$id`?context=edit"
  $rawPath = Join-Path $OutputDir "$prefix-$id-raw.json"
  $response.Content | Set-Content -Encoding UTF8 $rawPath
  $product = Convert-K20Json $response.Content
  $audit = Get-ProductAudit $product
  $audit | ConvertTo-Json -Depth 20 | Set-Content -Encoding UTF8 (Join-Path $OutputDir "$prefix-$id.json")
  return [pscustomobject]@{ Product = $product; Audit = $audit; HttpStatus = $response.StatusCode }
}

$fixed = @()
foreach ($id in @($request.fixed_product_ids)) {
  $result = Save-K20RawProduct -id ([int]$id) -prefix 'product'
  $fixed += $result.Audit
  $a = $result.Audit
  Write-Host "FIXED id=$($a.id) http=$($result.HttpStatus) price='$($a.price)' regular='$($a.regular_price)' sale='$($a.sale_price)' sku='$($a.sku)' stock='$($a.stock_status)' rating_count='$($a.rating_count)' avg='$($a.average_rating)'"
}

$mowjStatus = 'NOT_REQUESTED'
$mowjAudit = $null
$mowjHttpStatus = $null
if ($request.PSObject.Properties.Name -contains 'selected_mowj_product_id' -and [int]$request.selected_mowj_product_id -gt 0) {
  $mowjResult = Save-K20RawProduct -id ([int]$request.selected_mowj_product_id) -prefix 'mowj-unpriced'
  $mowjAudit = $mowjResult.Audit
  $mowjHttpStatus = $mowjResult.HttpStatus
  $allEmptyPrice = [string]::IsNullOrWhiteSpace([string]$mowjAudit.price) -and
                   [string]::IsNullOrWhiteSpace([string]$mowjAudit.regular_price) -and
                   [string]::IsNullOrWhiteSpace([string]$mowjAudit.sale_price)
  if ($allEmptyPrice -and -not [bool]$mowjAudit.purchasable) {
    $mowjStatus = 'CONFIRMED_UNPRICED_NOT_PURCHASABLE'
  } else {
    $mowjStatus = 'MISMATCH'
  }
  Write-Host "MOWJ id=$($mowjAudit.id) http=$mowjHttpStatus status=$mowjStatus price='$($mowjAudit.price)' regular='$($mowjAudit.regular_price)' sale='$($mowjAudit.sale_price)' stock='$($mowjAudit.stock_status)' purchasable='$($mowjAudit.purchasable)'"
}

$allReviewRows = @()
for ($page = 1; $page -le 10; $page++) {
  $response = Invoke-K20WooRaw "products/reviews?status=approved&per_page=100&page=$page&order=desc"
  $response.Content | Set-Content -Encoding UTF8 (Join-Path $OutputDir "approved-reviews-page-$page-raw.json")
  $parsed = Convert-K20Json $response.Content
  $rows = Convert-K20Array $parsed
  if ($rows.Count -eq 0) { break }
  foreach ($r in $rows) {
    if ($r -is [System.Array]) {
      foreach ($inner in $r) { $allReviewRows += $inner }
    } else {
      $allReviewRows += $r
    }
  }
  if ($rows.Count -lt 100) { break }
}

$reviewStatus = 'NOT_FOUND'
$reviewProductAudit = $null
$reviewEvidence = @()
$reviewProductHttpStatus = $null
$approvedReviewsForProductHttpStatus = $null

$firstReview = $null
foreach ($r in $allReviewRows) {
  if ($null -ne $r -and [string]$r.status -eq 'approved' -and [int]$r.product_id -gt 0) {
    $firstReview = $r
    break
  }
}

if ($null -ne $firstReview) {
  $reviewProductId = [int]$firstReview.product_id
  $reviewProductResult = Save-K20RawProduct -id $reviewProductId -prefix 'review-product'
  $reviewProductAudit = $reviewProductResult.Audit
  $reviewProductHttpStatus = $reviewProductResult.HttpStatus

  $reviewResponse = Invoke-K20WooRaw "products/reviews?product=$reviewProductId&status=approved&per_page=100&order=asc"
  $approvedReviewsForProductHttpStatus = $reviewResponse.StatusCode
  $reviewResponse.Content | Set-Content -Encoding UTF8 (Join-Path $OutputDir "approved-reviews-product-$reviewProductId-raw.json")
  $parsedProductReviews = Convert-K20Json $reviewResponse.Content
  $productReviewRows = Convert-K20Array $parsedProductReviews
  foreach ($r in $productReviewRows) {
    if ($r -is [System.Array]) {
      foreach ($inner in $r) {
        if ([string]$inner.status -eq 'approved') {
          $reviewEvidence += [ordered]@{ id=$inner.id; product_id=$inner.product_id; status=$inner.status; rating=$inner.rating; verified=$inner.verified; date_created_gmt=$inner.date_created_gmt }
        }
      }
    } elseif ([string]$r.status -eq 'approved') {
      $reviewEvidence += [ordered]@{ id=$r.id; product_id=$r.product_id; status=$r.status; rating=$r.rating; verified=$r.verified; date_created_gmt=$r.date_created_gmt }
    }
  }
  $reviewEvidence | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 (Join-Path $OutputDir "approved-reviews-product-$reviewProductId-summary.json")
  $reviewStatus = 'CONFIRMED'
  Write-Host "REVIEW product_id=$reviewProductId http=$reviewProductHttpStatus approved_review_http=$approvedReviewsForProductHttpStatus woo_rating_count='$($reviewProductAudit.rating_count)' avg='$($reviewProductAudit.average_rating)' approved_reviews=$($reviewEvidence.Count)"
} else {
  Write-Warning 'No approved WooCommerce product review was returned by the reviews endpoint.'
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
  mowj_discovery_source = 'Previously discovered via live Woo targeted search in run 34752073579'
  mowj_http_status = $mowjHttpStatus
  mowj_status = $mowjStatus
  selected_mowj_unpriced = $mowjAudit
  approved_reviews_scanned = $allReviewRows.Count
  review_status = $reviewStatus
  review_product_http_status = $reviewProductHttpStatus
  approved_reviews_for_product_http_status = $approvedReviewsForProductHttpStatus
  selected_review_product = $reviewProductAudit
  approved_review_count_in_artifact = $reviewEvidence.Count
  approved_reviews = @($reviewEvidence)
}
$summary | ConvertTo-Json -Depth 30 | Set-Content -Encoding UTF8 (Join-Path $OutputDir 'summary.json')
Write-Host "AUDIT_OK fixed=$($fixed.Count) mowj_status=$mowjStatus review_status=$reviewStatus scanned_reviews=$($allReviewRows.Count)"
