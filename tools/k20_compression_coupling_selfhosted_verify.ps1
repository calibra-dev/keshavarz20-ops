param(
  [Parameter(Mandatory=$true)][string]$RequestPath
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Fail([string]$Message) { throw $Message }
function Utf8FromBase64([string]$Value) { return [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($Value)) }
function Normalize-Digits([string]$Text) {
  if ($null -eq $Text) { return '' }
  $s = $Text
  for ($i=0; $i -lt 10; $i++) {
    $s = $s.Replace([char](0x06F0+$i),[char](0x30+$i))
    $s = $s.Replace([char](0x0660+$i),[char](0x30+$i))
  }
  $s = $s.Replace([char]0x200C,' ').Replace([char]0x066B,'.').Replace([char]0x066C,',')
  return $s
}
function Get-SizesMm([string]$Name) {
  $s = Normalize-Digits $Name
  $pair = [regex]::Match($s,'(?<!\d)(?<a>16|20|25|32|40|50|63|75|90|110|125|160|200)\s*(?:x|X|\u00D7|\*)\s*(?<b>16|20|25|32|40|50|63|75|90|110|125|160|200)(?!\d)')
  if ($pair.Success) { return @([int]$pair.Groups['a'].Value,[int]$pair.Groups['b'].Value) | Select-Object -Unique }
  $vals=@()
  $mmPattern='(?<!\d)(?<mm>16|20|25|32|40|50|63|75|90|110|125|160|200)\s*(?:\u0645\u06CC\u0644\u06CC(?:\u200C|\s*)?\u0645\u062A\u0631|mm\b)'
  foreach ($m in [regex]::Matches($s,$mmPattern,[Text.RegularExpressions.RegexOptions]::IgnoreCase)) { $vals += [int]$m.Groups['mm'].Value }
  return @($vals | Select-Object -Unique)
}
function Get-RecommendationBlock([string]$Html) {
  if ([string]::IsNullOrWhiteSpace($Html)) { return $null }
  $markers = @(
    (Utf8FromBase64 '2YLYt9i52KfYqiDZvtuM2LTZhtmH2KfYr9uMINio2LHYp9uMINiq2qnZhduM2YQg2K7YtyDZvtmE24zigIzYp9iq24zZhNmG'),
    (Utf8FromBase64 '2YLYt9i52KfYqiDZvtuM2LTZhtmH2KfYr9uMINio2LHYp9uMINiq2qnZhduM2YQg2K7YtyDZvtmE24wg2KfYqtuM2YTZhg==')
  )
  $idx=-1; $marker=$null
  foreach ($m in $markers) {
    $x=$Html.IndexOf($m,[StringComparison]::OrdinalIgnoreCase)
    if ($x -ge 0 -and ($idx -lt 0 -or $x -lt $idx)) { $idx=$x; $marker=$m }
  }
  if ($idx -lt 0) { return $null }
  $start=$Html.LastIndexOf('<h2',$idx,[StringComparison]::OrdinalIgnoreCase)
  if ($start -lt 0) { return $null }
  $end=$Html.IndexOf('<h2',$idx+$marker.Length,[StringComparison]::OrdinalIgnoreCase)
  if ($end -lt 0) { $end=$Html.Length }
  return $Html.Substring($start,$end-$start)
}

if (-not (Test-Path -LiteralPath $RequestPath)) { Fail "Request not found: $RequestPath" }
$cfg=Get-Content -Raw -LiteralPath $RequestPath | ConvertFrom-Json
$targetSlug=[string]$cfg.category_slug
$pipeSlug=[string]$cfg.pipe_category_slug
$expectedCount=[int]$cfg.expected_target_count
if ([string]::IsNullOrWhiteSpace($targetSlug) -or [string]::IsNullOrWhiteSpace($pipeSlug)) { Fail 'category_slug and pipe_category_slug are required.' }

$base=$env:WP_BASE_URL; $user=$env:WP_USERNAME; $pass=$env:WP_APP_PASSWORD
if ([string]::IsNullOrWhiteSpace($base) -or [string]::IsNullOrWhiteSpace($user) -or [string]::IsNullOrWhiteSpace($pass)) { Fail 'WordPress secrets are missing.' }
$base=$base.TrimEnd('/')
$auth=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$user`:$pass"))
$headers=@{ Authorization="Basic $auth"; Accept='application/json' }
function WooGet([string]$Path) { return Invoke-RestMethod -Uri ($base+'/'+$Path.TrimStart('/')) -Method Get -Headers $headers -TimeoutSec 180 }
function Get-AllProducts() {
  $all=@()
  for($page=1; $page -le 100; $page++) {
    $response=WooGet "wp-json/wc/v3/products?status=publish&per_page=100&page=$page&orderby=id&order=asc"
    $items=@()
    foreach($item in $response) { $items += $item }
    if($items.Count -eq 0) { break }
    foreach($item in $items) { $all += $item }
    if($items.Count -lt 100) { break }
  }
  return $all
}
function Test-CategoryId($Product,[int]$CategoryId) {
  foreach($c in @($Product.categories)) { if([int]$c.id -eq $CategoryId) { return $true } }
  return $false
}

$targetCats=@(WooGet ("wp-json/wc/v3/products/categories?slug="+[Uri]::EscapeDataString($targetSlug)+"&per_page=100"))
$pipeCats=@(WooGet ("wp-json/wc/v3/products/categories?slug="+[Uri]::EscapeDataString($pipeSlug)+"&per_page=100"))
if ($targetCats.Count -ne 1) { Fail "Expected exactly one target category, got $($targetCats.Count)." }
if ($pipeCats.Count -ne 1) { Fail "Expected exactly one pipe category, got $($pipeCats.Count)." }
$targetId=[int]$targetCats[0].id; $pipeId=[int]$pipeCats[0].id
$allProducts=@(Get-AllProducts)
if($allProducts.Count -eq 0) { Fail 'No published WooCommerce products were returned.' }
$targets=@($allProducts | Where-Object { Test-CategoryId $_ $targetId })
$pipes=@($allProducts | Where-Object { Test-CategoryId $_ $pipeId })
if ($expectedCount -gt 0 -and $targets.Count -ne $expectedCount) { Fail "Expected $expectedCount target products by live category membership, got $($targets.Count)." }

$pipeBySize=@{}
foreach ($p in $pipes) {
  $sizes=@(Get-SizesMm ([string]$p.name))
  if ($sizes.Count -ne 1) { continue }
  $k=[string][int]$sizes[0]
  if (-not $pipeBySize.ContainsKey($k)) { $pipeBySize[$k]=@() }
  $pipeBySize[$k] += $p
}

$fallbackMarker=Utf8FromBase64 '2YTbjNmG2qkg2LPYp9iu2Krar9uM'
$rows=@(); $failures=@()
foreach ($p in $targets) {
  $id=[int]$p.id; $name=[string]$p.name; $sizes=@(Get-SizesMm $name); $block=Get-RecommendationBlock ([string]$p.description)
  $errors=@()
  if ($sizes.Count -lt 1 -or $sizes.Count -gt 2) { $errors += 'size_parse_failed' }
  if ($null -eq $block) { $errors += 'recommendation_block_missing' }
  if ($null -ne $block) {
    if ($block -match '__trashed|_trashed') { $errors += 'stale_link_present' }
    $linkCount=@([regex]::Matches($block,'<a\b[^>]*href=["''][^"'']+["''][^>]*>',[Text.RegularExpressions.RegexOptions]::IgnoreCase)).Count
    if ($linkCount -lt 1) { $errors += 'no_links' }
    $normBlock=Normalize-Digits $block
    foreach ($s0 in $sizes) {
      $s=[int]$s0
      if ($normBlock -notmatch "(?<!\d)$s(?!\d)") { $errors += "size_copy_missing_$s" }
      $key=[string]$s
      if ($pipeBySize.ContainsKey($key) -and @($pipeBySize[$key]).Count -gt 0) {
        $matched=$false
        foreach ($pipe in @($pipeBySize[$key])) { if ($block.IndexOf([string]$pipe.permalink,[StringComparison]::OrdinalIgnoreCase) -ge 0) { $matched=$true; break } }
        if (-not $matched) { $errors += "same_size_pipe_link_missing_$s" }
      } else {
        if ($block.IndexOf($fallbackMarker,[StringComparison]::OrdinalIgnoreCase) -lt 0) { $errors += "missing_pipe_fallback_copy_$s" }
      }
    }
  }
  $ok=($errors.Count -eq 0)
  $row=[ordered]@{ id=$id; name=$name; sizes_mm=@($sizes); ok=$ok; errors=@($errors) }
  $rows += $row
  if (-not $ok) { $failures += $row }
}

$report=[ordered]@{
  ok=($failures.Count -eq 0);
  verified_utc=[DateTime]::UtcNow.ToString('o');
  runner=[ordered]@{ name=$env:RUNNER_NAME; os=$env:RUNNER_OS; arch=$env:RUNNER_ARCH };
  route='GitHub Actions -> self-hosted Windows runner -> WooCommerce REST API';
  site_write=$false;
  published_product_count=$allProducts.Count;
  target_category=[ordered]@{id=$targetId;name=[string]$targetCats[0].name;slug=[string]$targetCats[0].slug;direct_count=[int]$targetCats[0].count};
  target_count=$targets.Count;
  pipe_category=[ordered]@{id=$pipeId;name=[string]$pipeCats[0].name;slug=[string]$pipeCats[0].slug};
  pipe_count=$pipes.Count;
  verified_count=@($rows | Where-Object {$_.ok}).Count;
  failure_count=$failures.Count;
  failures=@($failures);
  products=@($rows)
}
$outDir=Join-Path $env:RUNNER_TEMP 'k20-compression-coupling-selfhosted-verify'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$reportPath=Join-Path $outDir 'report.json'
$report | ConvertTo-Json -Depth 50 | Set-Content -LiteralPath $reportPath -Encoding utf8
Write-Host "SELFHOSTED_COUPLING_VERIFY published=$($allProducts.Count) targets=$($targets.Count) verified=$(@($rows|Where-Object{$_.ok}).Count) failures=$($failures.Count) runner=$env:RUNNER_NAME"
if ($failures.Count -gt 0) { Fail "Independent self-hosted verification failed for $($failures.Count) products." }
