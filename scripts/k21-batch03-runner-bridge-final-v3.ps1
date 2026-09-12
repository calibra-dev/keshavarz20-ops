$ErrorActionPreference='Stop'
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12

foreach ($k in @('WP_BASE_URL','WP_USERNAME','WP_APP_PASSWORD','GH_TOKEN','REPO')) {
  if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($k))) { throw "Missing required execution context: $k" }
}

$ids=@(
  136218,136215,136212,136206,136209,136187,136185,136182,136179,136176,
  136172,142056,142055,142049,142047,142045,142043,142041,142039,142037,
  142032,142031,142030,142029,142023,142000,142001,141994,141993,141945,
  141937,141879,141869,141868,141867,141866,141861,141858,141855,141850,
  141846,141842,141838,141832,141829,141824,141806,141805,141804,141803
)
if ($ids.Count -ne 50 -or (@($ids|Sort-Object -Unique)).Count -ne 50) { throw 'Locked ID guard invalid' }

$endpoint="$($env:WP_BASE_URL.TrimEnd('/'))/wp-json/keshavarz20-ops/v2/execute"
$pair="$($env:WP_USERNAME):$($env:WP_APP_PASSWORD)"
$auth=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($pair))
$gh=@{Authorization="Bearer $env:GH_TOKEN";Accept='application/vnd.github+json';'X-GitHub-Api-Version'='2022-11-28';'User-Agent'='keshavarz20-b03-final-v3'}

function Bridge([object]$p) {
  $body=$p|ConvertTo-Json -Depth 30 -Compress
  try {
    $r=Invoke-WebRequest -Uri $endpoint -Method Post -Headers @{Authorization="Basic $auth";Accept='application/json'} -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -UseBasicParsing -TimeoutSec 180
  } catch {
    throw "Bridge transport failed: $($_.Exception.Message)"
  }
  if ([int]$r.StatusCode -lt 200 -or [int]$r.StatusCode -ge 300) { throw "Bridge HTTP $($r.StatusCode)" }
  $j=$r.Content|ConvertFrom-Json
  if (-not $j.ok) { throw "Bridge ok=false for $($p.mode)/$($p.resource)/$($p.id)" }
  return $j
}
function Inspect([string]$res,[int]$id) {
  $r=Bridge ([ordered]@{mode='inspect';resource=$res;id=$id;query=@{};changes=@{};confirm=$false})
  if ($null -eq $r.before) { throw "Missing snapshot $res/$id" }
  return $r.before
}
function Norm([object]$v) {
  if ($null -eq $v) { return '' }
  $s=([string]$v).Replace('ي','ی').Replace('ك','ک')
  return ([regex]::Replace($s,'\s+',' ')).Trim()
}
function Commas([string]$s) { if ([string]::IsNullOrWhiteSpace($s)){return 0}; return ([regex]::Matches($s,'[,،]')).Count }
function BadFocus([string]$s) {
  $n=Norm $s
  if ([string]::IsNullOrWhiteSpace($n) -or $n.Length -gt 110 -or (Commas $n) -gt 1) { return $true }
  foreach($x in @('فروشگاه ایران کشت','کشاورزی بیست','انواع بذر،انواع سم،انواع کود','انواع بذر,انواع سم,انواع کود')) { if($n.Contains($x)){return $true} }
  return $false
}
function BadTag([string]$s) {
  $n=Norm $s
  if ([string]::IsNullOrWhiteSpace($n) -or $n.Length -gt 80 -or (Commas $n) -ge 2) { return $true }
  foreach($x in @('فروشگاه ایران کشت','کشاورزی بیست')) { if($n.Contains($x)){return $true} }
  return @('خرید','قیمت','کشاورزی','فروشگاه','محصولات کشاورزی','فروشگاه کشاورزی','کشاورز بیست','کشاورزی بیست','فروشگاه ایران کشت') -contains $n
}
function Canon([object]$v) { if($null -eq $v){return '__NULL__'}; return ($v|ConvertTo-Json -Depth 30 -Compress) }
function Save-Result([object]$result) {
  $resultPath='k21-b03-runner-bridge-results/2026-09-10-b03-101-150-final-v3.json'
  $encoded=(($resultPath -split '/')|ForEach-Object{[Uri]::EscapeDataString($_)}) -join '/'
  $api="https://api.github.com/repos/$env:REPO/contents/$encoded"
  $existingSha=$null
  try {
    $existing=Invoke-RestMethod -Method Get -Uri "$($api)?ref=main" -Headers $gh -TimeoutSec 60
    $existingSha=$existing.sha
  } catch {
    if(-not ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404)){throw}
  }
  $json=$result|ConvertTo-Json -Depth 100
  $payload=[ordered]@{message='audit: record Batch03 101-150 final Runner Bridge v3 gate';content=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($json));branch='main'}
  if($existingSha){$payload['sha']=$existingSha}
  Invoke-RestMethod -Method Put -Uri $api -Headers $gh -ContentType 'application/json' -Body ($payload|ConvertTo-Json -Depth 20) -TimeoutSec 60|Out-Null
}

$protected=@('id','title','slug','status','url','excerpt','content','featured_media','yoast_title','yoast_metadesc','category_ids','sku','regular_price','sale_price','stock_status','manage_stock','stock_quantity')
$termCache=@{}
$rows=@(); $errors=@(); $updated=0; $noop=0; $focusUpdates=0; $tagUpdates=0; $tagsRemoved=0

foreach($productId in $ids) {
  $row=[ordered]@{id=$productId;started_at_utc=[DateTime]::UtcNow.ToString('o')}
  try {
    $before=Inspect 'product' $productId
    if([int]$before.id -ne $productId){throw 'Product ID readback mismatch'}
    $row.title=Norm $before.title; $row.status=$before.status
    $changes=[ordered]@{}; $removed=@(); $reasons=@()

    if(BadFocus ([string]$before.yoast_focuskw)) {
      $changes['yoast_focuskw']=Norm $before.title
      $reasons+='repair_bad_focus_with_exact_live_title'
    }

    $oldTags=@($before.tag_ids|ForEach-Object{[int]$_}); $keep=@()
    foreach($tid in $oldTags) {
      $key=[string]$tid
      if(-not $termCache.ContainsKey($key)){ $termCache[$key]=Inspect 'product_tag' $tid }
      $t=$termCache[$key]
      if(BadTag ([string]$t.name)){ $removed += [ordered]@{id=$tid;name=$t.name} } else { $keep += $tid }
    }
    if((Canon @($oldTags|Sort-Object)) -ne (Canon @($keep|Sort-Object))){ $changes['tag_ids']=@($keep); $reasons+='remove_only_proven_spam_tags' }

    $after=$before
    if($changes.Count -gt 0) {
      $null=Bridge ([ordered]@{mode='apply';resource='product';id=$productId;query=@{};changes=$changes;confirm=$true})
      $after=Inspect 'product' $productId
      foreach($f in $protected){ if((Canon $before.$f) -ne (Canon $after.$f)){throw "Protected field drift: $f"} }
      if(($changes.Keys -contains 'yoast_focuskw') -and (Norm $after.yoast_focuskw) -ne (Norm $changes['yoast_focuskw'])){throw 'Focus readback mismatch'}
      if($changes.Keys -contains 'tag_ids'){
        if((Canon @($after.tag_ids|ForEach-Object{[int]$_}|Sort-Object)) -ne (Canon @($changes['tag_ids']|Sort-Object))){throw 'Tag readback mismatch'}
      }
      $row.result='PASS_UPDATED'; $updated++
      if($changes.Keys -contains 'yoast_focuskw'){$focusUpdates++}
      if($changes.Keys -contains 'tag_ids'){$tagUpdates++;$tagsRemoved += $removed.Count}
    } else {
      $row.result='PASS_NO_OP'; $noop++
    }

    if(BadFocus ([string]$after.yoast_focuskw)){throw 'Bad focus remains'}
    foreach($tid in @($after.tag_ids|ForEach-Object{[int]$_})){
      $key=[string]$tid
      if(-not $termCache.ContainsKey($key)){ $termCache[$key]=Inspect 'product_tag' $tid }
      if(BadTag ([string]$termCache[$key].name)){throw "Bad tag remains: $tid"}
    }
    if($productId -eq 141805){
      $c=Norm $after.content
      if(-not ($c.Contains('هایپرهیوم') -or $c.Contains('Hyper Hum'))){throw '141805 Hyper Hum identity missing'}
      if($c.Contains('Fisher XGreen') -or $c.Contains('کود ماهی فیشر')){throw '141805 Fisher mismatch remains'}
    }
    $row.changed_fields=@($changes.Keys); $row.reasons=$reasons; $row.removed_tags=$removed
    $row.final_focuskw=$after.yoast_focuskw; $row.final_tag_ids=@($after.tag_ids); $row.finished_at_utc=[DateTime]::UtcNow.ToString('o')
  } catch {
    $row.result='FAIL'; $row.error=$_.Exception.Message; $errors += [ordered]@{id=$productId;error=$_.Exception.Message}
  }
  $rows += [pscustomobject]$row
}

$passed=@($rows|Where-Object{$_.result -in @('PASS_UPDATED','PASS_NO_OP')}).Count
$result=[ordered]@{
  ok=($passed -eq 50 -and $errors.Count -eq 0)
  scope='locked original products 101-150 only'
  source_of_scope='exact 50 IDs locked from reference 1064-product snapshot; independent of current live ordering'
  product_count=50; passed=$passed; failed=$errors.Count
  stats=[ordered]@{updated=$updated;no_op=$noop;focuskw_updated=$focusUpdates;tag_relations_updated=$tagUpdates;tags_removed=$tagsRemoved}
  rules=[ordered]@{writes_allowed=@('yoast_focuskw','tag_ids');categories_preserved=$true;commerce_preserved=$true;url_slug_title_image_preserved=$true;readback_after_every_write=$true;known_141805_identity_guard=$true}
  errors=$errors; rows=$rows; finished_at_utc=[DateTime]::UtcNow.ToString('o')
}

Save-Result $result
Write-Host "BATCH03_FINAL_V3 passed=$passed failed=$($errors.Count) updated=$updated no_op=$noop"
if(-not $result.ok){throw "Batch03 gate failed: passed=$passed failed=$($errors.Count)"}
