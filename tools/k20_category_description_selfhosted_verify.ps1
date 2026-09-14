param(
  [Parameter(Mandatory=$true)][string]$RequestPath
)

$ErrorActionPreference='Stop'
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
function Fail([string]$Message){throw $Message}

if(-not(Test-Path -LiteralPath $RequestPath)){Fail "Request not found: $RequestPath"}
$raw=[Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($RequestPath))
if($raw.Length -gt 0 -and [int][char]$raw[0] -eq 0xFEFF){$raw=$raw.Substring(1)}
$cfg=$raw|ConvertFrom-Json
$slug=[string]$cfg.category_slug
$expectedName=[string]$cfg.expected_name
$minChars=[int]$cfg.min_description_chars
$minH2=[int]$cfg.min_h2
$minH3=[int]$cfg.min_h3
$requiredPhrases=@($cfg.required_phrases)
$requiredLinks=@($cfg.required_links)
if([string]::IsNullOrWhiteSpace($slug)){Fail 'category_slug is required.'}

$base=$env:WP_BASE_URL;$user=$env:WP_USERNAME;$pass=$env:WP_APP_PASSWORD
if([string]::IsNullOrWhiteSpace($base)-or[string]::IsNullOrWhiteSpace($user)-or[string]::IsNullOrWhiteSpace($pass)){Fail 'WordPress secrets are missing.'}
$base=$base.TrimEnd('/');$auth=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$user`:$pass"));$headers=@{Authorization="Basic $auth";Accept='application/json'}
$cats=@(Invoke-RestMethod -Uri ($base+'/wp-json/wc/v3/products/categories?slug='+[Uri]::EscapeDataString($slug)+'&per_page=100') -Method Get -Headers $headers -TimeoutSec 180)
if($cats.Count -ne 1){Fail "Expected exactly one category for slug $slug; got $($cats.Count)."}
$c=$cats[0];$html=[string]$c.description;$errors=@()
if(-not[string]::IsNullOrWhiteSpace($expectedName)-and[string]$c.name-ne$expectedName){$errors+='name_mismatch'}
if($minChars -gt 0 -and $html.Length -lt $minChars){$errors+="description_too_short_$($html.Length)"}
$h2=@([regex]::Matches($html,'<h2\b',[Text.RegularExpressions.RegexOptions]::IgnoreCase)).Count
$h3=@([regex]::Matches($html,'<h3\b',[Text.RegularExpressions.RegexOptions]::IgnoreCase)).Count
$h1=@([regex]::Matches($html,'<h1\b',[Text.RegularExpressions.RegexOptions]::IgnoreCase)).Count
if($minH2 -gt 0 -and $h2 -lt $minH2){$errors+="h2_count_$h2"}
if($minH3 -gt 0 -and $h3 -lt $minH3){$errors+="h3_count_$h3"}
if($h1 -ne 0){$errors+="unexpected_h1_$h1"}
foreach($p in $requiredPhrases){if($html.IndexOf([string]$p,[StringComparison]::OrdinalIgnoreCase)-lt0){$errors+="missing_phrase::$p"}}
foreach($l in $requiredLinks){if($html.IndexOf([string]$l,[StringComparison]::OrdinalIgnoreCase)-lt0){$errors+="missing_link::$l"}}
$ok=($errors.Count -eq 0)
$report=[ordered]@{ok=$ok;verified_utc=[DateTime]::UtcNow.ToString('o');runner=[ordered]@{name=$env:RUNNER_NAME;os=$env:RUNNER_OS;arch=$env:RUNNER_ARCH};route='GitHub Actions -> self-hosted Windows runner -> WooCommerce REST API';site_write=$false;category=[ordered]@{id=[int]$c.id;name=[string]$c.name;slug=[string]$c.slug};description_chars=$html.Length;h1_count=$h1;h2_count=$h2;h3_count=$h3;required_phrase_count=$requiredPhrases.Count;required_link_count=$requiredLinks.Count;errors=@($errors)}
$outDir=Join-Path $env:RUNNER_TEMP 'k20-category-description-selfhosted-verify';New-Item -ItemType Directory -Force -Path $outDir|Out-Null
$report|ConvertTo-Json -Depth 20|Set-Content -LiteralPath (Join-Path $outDir 'report.json') -Encoding utf8
Write-Host "CATEGORY_VERIFY id=$([int]$c.id) chars=$($html.Length) h2=$h2 h3=$h3 failures=$($errors.Count) runner=$env:RUNNER_NAME"
if(-not$ok){Fail "Category description independent verification failed with $($errors.Count) errors."}
