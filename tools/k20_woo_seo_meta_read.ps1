param(
  [Parameter(Mandatory=$true)] [string]$ConfigPath
)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
$config = Get-Content -Raw -LiteralPath $ConfigPath -Encoding UTF8 | ConvertFrom-Json
$productId = [int]$config.product_id
if ($productId -le 0) { throw 'product_id must be a positive integer' }

foreach ($name in @('WP_BASE_URL','WP_USERNAME','WP_APP_PASSWORD')) {
  if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($name))) { throw "Missing $name" }
}

$base = $env:WP_BASE_URL.TrimEnd('/')
$pass = $env:WP_APP_PASSWORD -replace '\s',''
$auth = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$($env:WP_USERNAME):$pass"))
$headers = @{ Authorization = "Basic $auth"; Accept='application/json'; 'User-Agent'='k20-seo-meta-read/1.0' }
$product = Invoke-RestMethod -Method Get -Uri "$base/wp-json/wc/v3/products/$productId" -Headers $headers -TimeoutSec 120

$pattern = '(?i)(rank[_-]?math|yoast|wpseo|seo|meta[_-]?(title|description|desc)|canonical|robots)'
$seoMeta = @($product.meta_data | Where-Object { [string]$_.key -match $pattern } | ForEach-Object {
  $value = $_.value
  if ($value -is [string]) {
    $text = [string]$value
    if ($text.Length -gt 2000) { $text = $text.Substring(0,2000) + '...[truncated]' }
    $value = $text
  }
  [ordered]@{ id=$_.id; key=$_.key; value=$value }
})

$result = [ordered]@{
  product_id = $product.id
  name = $product.name
  slug = $product.slug
  permalink = $product.permalink
  seo_meta_count = $seoMeta.Count
  seo_meta = $seoMeta
}
Write-Host ('SEO_META=' + ($result | ConvertTo-Json -Depth 12 -Compress))
Write-Host "SEO_META_READ_OK=$productId"
