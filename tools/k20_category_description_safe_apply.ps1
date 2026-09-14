param(
  [Parameter(Mandatory=$true)][string]$RequestPath
)

$ErrorActionPreference='Stop'
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
function Fail([string]$Message){throw $Message}
function HashText([string]$Text){if($null-eq$Text){$Text=''};$sha=[Security.Cryptography.SHA256]::Create();try{return([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($Text)))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}}
function ProtectedHash($c){$o=[ordered]@{id=[int]$c.id;name=[string]$c.name;slug=[string]$c.slug;parent=[int]$c.parent;display=[string]$c.display;menu_order=[int]$c.menu_order;image_id=if($c.image){[int]$c.image.id}else{$null}};return HashText($o|ConvertTo-Json -Compress)}
function PlainText([string]$Html){if($null-eq$Html){return ''};$x=[regex]::Replace($Html,'<[^>]+>',' ');$x=[Net.WebUtility]::HtmlDecode($x);return([regex]::Replace($x,'\s+',' ')).Trim()}
function Links([string]$Html){$out=@();foreach($m in [regex]::Matches([string]$Html,'href\s*=\s*["''](?<u>[^"'']+)["'']',[Text.RegularExpressions.RegexOptions]::IgnoreCase)){$out+=[Net.WebUtility]::HtmlDecode($m.Groups['u'].Value)};return @($out|Sort-Object -Unique)}
function TagCount([string]$Html,[string]$Tag){return @([regex]::Matches([string]$Html,('<'+[regex]::Escape($Tag)+'\b'),[Text.RegularExpressions.RegexOptions]::IgnoreCase)).Count}
function SemanticCheck([string]$Actual,[string]$Desired){
  $errors=@()
  if((HashText(PlainText $Actual))-ne(HashText(PlainText $Desired))){$errors+='visible_text_mismatch'}
  foreach($u in @(Links $Desired)){if($Actual.IndexOf($u,[StringComparison]::OrdinalIgnoreCase)-lt0){$errors+="missing_link::$u"}}
  foreach($tag in @('h2','h3','table','ol','ul')){if((TagCount $Actual $tag)-lt(TagCount $Desired $tag)){$errors+="tag_count_mismatch::$tag"}}
  if((TagCount $Actual 'h1')-ne0){$errors+='unexpected_h1'}
  return [pscustomobject]@{ok=($errors.Count-eq0);errors=@($errors);actual_text_sha256=HashText(PlainText $Actual);desired_text_sha256=HashText(PlainText $Desired)}
}

if(-not(Test-Path -LiteralPath $RequestPath)){Fail "Request not found: $RequestPath"}
$cfgRaw=[Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($RequestPath))
if($cfgRaw.Length -gt 0 -and [int][char]$cfgRaw[0] -eq 0xFEFF){$cfgRaw=$cfgRaw.Substring(1)}
$cfg=$cfgRaw|ConvertFrom-Json
$slug=[string]$cfg.category_slug;$expectedName=[string]$cfg.expected_name;$desired=[string]$cfg.description_html
if([string]::IsNullOrWhiteSpace($slug)-or[string]::IsNullOrWhiteSpace($desired)){Fail 'category_slug and description_html are required.'}

$base=$env:WP_BASE_URL;$user=$env:WP_USERNAME;$pass=$env:WP_APP_PASSWORD
if([string]::IsNullOrWhiteSpace($base)-or[string]::IsNullOrWhiteSpace($user)-or[string]::IsNullOrWhiteSpace($pass)){Fail 'WordPress secrets are missing.'}
$base=$base.TrimEnd('/');$auth=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$user`:$pass"));$headers=@{Authorization="Basic $auth";Accept='application/json'}
function Woo([string]$Method,[string]$Path,$Body=$null){
  $a=@{Uri=$base+'/'+$Path.TrimStart('/');Method=$Method;Headers=$headers;TimeoutSec=180}
  if($null-ne$Body){
    $json=$Body|ConvertTo-Json -Depth 30 -Compress
    $a.ContentType='application/json; charset=utf-8'
    $a.Body=[Text.Encoding]::UTF8.GetBytes($json)
  }
  return Invoke-RestMethod @a
}

$cats=@(Woo 'GET' ("wp-json/wc/v3/products/categories?slug="+[Uri]::EscapeDataString($slug)+"&per_page=100"))
if($cats.Count-ne1){Fail "Expected exactly one category for slug $slug; got $($cats.Count)."}
$before=$cats[0];$id=[int]$before.id
if(-not[string]::IsNullOrWhiteSpace($expectedName)-and[string]$before.name-ne$expectedName){Fail "Category name guard failed. Live='$([string]$before.name)' expected='$expectedName'."}
$beforeProtected=ProtectedHash $before;$beforeDescription=[string]$before.description;$beforePlainHash=HashText(PlainText $beforeDescription);$changed=$false;$rolledBack=$false;$after=$null
try{
  $currentCheck=SemanticCheck $beforeDescription $desired
  if(-not$currentCheck.ok){$null=Woo 'PUT' "wp-json/wc/v3/products/categories/$id" ([ordered]@{description=$desired});$changed=$true}
  $after=Woo 'GET' "wp-json/wc/v3/products/categories/$id"
  $afterCheck=SemanticCheck ([string]$after.description) $desired
  if(-not$afterCheck.ok){Fail ("Category semantic readback failed: "+(@($afterCheck.errors)-join';'))}
  if((ProtectedHash $after)-ne$beforeProtected){Fail 'Protected category fields changed.'}
  $report=[ordered]@{ok=$true;changed=$changed;rolled_back=$false;verified_utc=[DateTime]::UtcNow.ToString('o');runner=[ordered]@{name=$env:RUNNER_NAME;os=$env:RUNNER_OS;arch=$env:RUNNER_ARCH};route='GitHub Actions -> self-hosted Windows runner -> WooCommerce REST API';category=[ordered]@{id=$id;name=[string]$after.name;slug=[string]$after.slug};before_visible_text_sha256=$beforePlainHash;after_visible_text_sha256=$afterCheck.actual_text_sha256;desired_visible_text_sha256=$afterCheck.desired_text_sha256;description_chars=([string]$after.description).Length;h2_count=TagCount ([string]$after.description) 'h2';h3_count=TagCount ([string]$after.description) 'h3';table_count=TagCount ([string]$after.description) 'table';link_count=@(Links ([string]$after.description)).Count;protected_integrity=$true;site_write=$changed;semantic_verified=$true}
}catch{
  $err=$_.Exception.Message
  $post=[ordered]@{chars=0;visible_text_sha256=$null;h2=0;h3=0;table=0;ol=0;ul=0;links=0}
  if($null-ne$after){$post=[ordered]@{chars=([string]$after.description).Length;visible_text_sha256=HashText(PlainText([string]$after.description));h2=TagCount([string]$after.description)'h2';h3=TagCount([string]$after.description)'h3';table=TagCount([string]$after.description)'table';ol=TagCount([string]$after.description)'ol';ul=TagCount([string]$after.description)'ul';links=@(Links([string]$after.description)).Count}}
  if($changed){
    try{
      $null=Woo 'PUT' "wp-json/wc/v3/products/categories/$id" ([ordered]@{description=$beforeDescription})
      $rollback=Woo 'GET' "wp-json/wc/v3/products/categories/$id"
      $rollbackTextHash=HashText(PlainText([string]$rollback.description))
      if($rollbackTextHash-eq$beforePlainHash-and(ProtectedHash $rollback)-eq$beforeProtected){$rolledBack=$true}
    }catch{}
  }
  $outDir=Join-Path $env:RUNNER_TEMP 'k20-category-description-safe-apply';New-Item -ItemType Directory -Force -Path $outDir|Out-Null
  [ordered]@{ok=$false;error=$err;changed=$changed;rolled_back=$rolledBack;category_id=$id;verified_utc=[DateTime]::UtcNow.ToString('o');runner_name=$env:RUNNER_NAME;before_visible_text_sha256=$beforePlainHash;post_write_snapshot=$post}|ConvertTo-Json -Depth 20|Set-Content -LiteralPath (Join-Path $outDir 'report.json') -Encoding utf8
  throw
}
$outDir=Join-Path $env:RUNNER_TEMP 'k20-category-description-safe-apply';New-Item -ItemType Directory -Force -Path $outDir|Out-Null
$report|ConvertTo-Json -Depth 30|Set-Content -LiteralPath (Join-Path $outDir 'report.json') -Encoding utf8
Write-Host "CATEGORY_DESCRIPTION_OK id=$id changed=$changed semantic=true protected=true chars=$($report.description_chars) h2=$($report.h2_count) h3=$($report.h3_count) runner=$env:RUNNER_NAME"
