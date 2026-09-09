$ErrorActionPreference='Stop'
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
$LOCKED_TOTAL=1064
$EXPECTED_B05=@(141523,141515,141516,141517,141518,141513,141505,141504,141503,141502,141506,141479,141480,141481,141482,141483,141471,141470,141469,141468,141467,141466,141448,141453,141452,141451,141455,141454,141444,141442,141367,141363,141356,141351,141298,141222,141221,141220,141218,141217,141216,141201,141202,141199,141197,141198,141196,141188,135383,141128)
$PROTECTED=@('id','title','slug','status','url','featured_media','sku','regular_price','sale_price','stock_status','manage_stock','stock_quantity')
$base=($env:WP_BASE_URL).TrimEnd('/'); $user=$env:WP_USERNAME; $pass=$env:WP_APP_PASSWORD
if(!$base -or !$user -or !$pass){throw 'Missing required WordPress environment'}
$auth=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$user`:$pass"))
$wpHeaders=@{Authorization="Basic $auth";Accept='application/json';'Content-Type'='application/json; charset=utf-8';'User-Agent'='keshavarz20-batch19-v5'}
function J($x){if($null -eq $x){return 'null'};return ($x|ConvertTo-Json -Depth 40 -Compress)}
function N([object]$x){if($null -eq $x){return ''};return (([string]$x).Replace('ي','ی').Replace('ك','ک') -replace '\s+',' ').Trim()}
function HasLegacy([string]$s){if(!$s){return $false};return $s.Contains('فروشگاه ایران کشت') -or $s.Contains('کشاورزی بیست') -or $s.Contains('انواع بذر،انواع سم،انواع کود') -or $s.Contains('انواع بذر,انواع سم,انواع کود') -or $s.Contains('hiagro.ir')}
function Clean([string]$s){if(!$s){return $s};$o=$s.Replace('فروشگاه ایران کشت','کشاورز بیست').Replace('کشاورزی بیست','کشاورز بیست');$o=$o.Replace('انواع بذر،انواع سم،انواع کود','نهاده‌ها و تجهیزات کشاورزی').Replace('انواع بذر,انواع سم,انواع کود','نهاده‌ها و تجهیزات کشاورزی');$o=$o -replace 'https?://(?:www\.)?hiagro\.ir[^\s"''<]+','';return $o}
function CCount([string]$s){if(!$s){return 0};return ([regex]::Matches($s,'[,،]')).Count}
function ShortTitle([string]$s){$t=N $s;if($t.Length -le 56){return $t};$c=$t.Substring(0,56);$p=$c.LastIndexOf(' ');if($p -gt 34){$c=$c.Substring(0,$p)};return $c.Trim()}
function Meta([string]$t){$x=N $t;return "$x؛ راهنمای انتخاب و بررسی مشخصات در کشاورز بیست. پیش از سفارش یا مصرف، اطلاعات درج‌شده روی همان کالا و سازگاری آن با نیاز خود را کنترل کنید."}
function Excerpt([string]$t){$x=[Net.WebUtility]::HtmlEncode((N $t));return "<div dir=`"rtl`"><p><strong>$x</strong>؛ برای انتخاب مطمئن، مشخصات درج‌شده روی همین کالا، کاربرد موردنظر و شرایط استفاده را با نیاز خود تطبیق دهید. در نهاده‌ها، برچسب و دستور رسمی همان بسته ملاک مصرف است.</p></div>"}
function Content([string]$t){
  $x=[Net.WebUtility]::HtmlEncode((N $t));$n=N $t
  if($n -match 'سم|حشره|قارچ|علف|کنه|نماتد|حلزون|آفت|کارت زرد|چسب'){
    $lead='این کالا در گروه مدیریت آفات و حفاظت گیاه بررسی می‌شود. نام تجاری به‌تنهایی برای تعیین ماده مؤثره، هدف مصرف، مقدار مصرف، دوره کارنس یا محدودیت اختلاط کافی نیست؛ این موارد باید از برچسب رسمی همان بسته یا منبع ثبتی معتبر کنترل شوند.'
    $specific='<h2>قبل از مصرف چه چیزهایی را کنترل کنیم؟</h2><ul><li>نام کامل محصول، شکل یا فرمولاسیون درج‌شده روی بسته و تاریخ اعتبار را بخوانید.</li><li>آفت یا بیماری هدف، محصول زراعی مجاز، مقدار مصرف، فاصله تکرار و دوره کارنس را فقط از برچسب رسمی همان کالا بردارید.</li><li>هشدارهای ایمنی، تجهیزات حفاظت فردی، شرایط نگهداری و محدودیت اختلاط را رعایت کنید.</li></ul><h2>مصرف ایمن و مسئولانه</h2><p>کشاورز بیست برای نهاده‌ای که برچسب معتبر آن در دسترس نیست، دوز یا برنامه اختلاط حدس نمی‌زند. اگر مشخصات بسته با صفحه محصول تفاوت داشت، برچسب رسمی همان بسته را ملاک قرار دهید و پیش از مصرف تطبیق بگیرید.</p>'
  } elseif($n -match 'کود|هیوم|کلسیم|آهن|روی|منگنز|فسفر|پتاس|NPK|جلبک|آمینو'){
    $lead='این کالا در برنامه تغذیه گیاه بررسی می‌شود. درصد عناصر، مقدار مصرف، روش کاربرد و سازگاری باید از برچسب یا دیتاشیت معتبر همان محصول خوانده شود و شرایط خاک، آب، گیاه و مرحله رشد در تصمیم لحاظ شود.'
    $specific='<h2>جایگاه در برنامه تغذیه</h2><p>انتخاب کود فقط با نام تجاری انجام نمی‌شود. هدف تغذیه، آزمون خاک یا آب، برنامه فعلی مزرعه و اطلاعات درج‌شده روی همان بسته باید کنار هم بررسی شوند.</p><h2>قبل از مصرف</h2><ul><li>آنالیز تضمین‌شده و دستور مصرف روی بسته را بخوانید.</li><li>در صورت اختلاط، سازگاری را طبق دستور سازنده بررسی کنید.</li><li>مقدار مصرف را از محصول مشابه یا حافظه بازار تعمیم ندهید.</li></ul>'
  } else {
    $lead='این کالا برای تکمیل بخشی از تجهیزات کشاورزی، شبکه آبیاری یا انتقال آب بررسی می‌شود. سایز، نوع اتصال، ابعاد واقعی و سازگاری با قطعات موجود پروژه باید پیش از سفارش تطبیق داده شوند.'
    $specific='<h2>نصب و تطبیق</h2><p>پیش از نصب، سایز و نوع اتصال را با قطعات موجود کنترل کنید. هنگام مونتاژ از کجی، فشار اضافی یا بستن نامتوازن جلوگیری کنید و پس از راه‌اندازی نشتی و عملکرد غیرعادی را بررسی کنید. فشار کاری یا جنس قطعه بدون سند همان مدل حدس زده نمی‌شود.</p>'
  }
  return "<article dir=`"rtl`"><h2>$x</h2><p><strong>$x</strong>؛ $lead</p><h2>پیش از خرید چه چیزهایی را بررسی کنیم؟</h2><ul><li>نام دقیق محصول، مدل، سایز، وزن یا حجم را با نیاز واقعی تطبیق دهید.</li><li>عکس، بدنه، بسته‌بندی، برچسب یا کاتالوگ همان کالا را مبنای مشخصات فنی قرار دهید.</li><li>اگر بین دو مدل مردد هستید، مشخصات پروژه یا مزرعه را پیش از سفارش آماده کنید تا انتخاب اشتباه کمتر شود.</li></ul>$specific<h2>اشتباهات رایج</h2><ul><li>انتخاب صرفاً بر اساس شباهت نام یا ظاهر محصول؛</li><li>استفاده از مشخصات محصول مشابه بدون تأیید همان مدل؛</li><li>نادیده گرفتن محدودیت‌های نصب، مصرف، نگهداری یا ایمنی.</li></ul><h2>پرسش‌های متداول</h2><details><summary>چطور مطمئن شوم همین محصول مناسب است؟</summary><p>نام و مشخصات واقعی همین کالا را با نیاز پروژه یا برنامه مزرعه تطبیق دهید و در صورت ابهام، پیش از سفارش استعلام بگیرید.</p></details><details><summary>آیا می‌توان مشخصات فنی یا مقدار مصرف را فقط از نام محصول تعیین کرد؟</summary><p>خیر. مشخصات فنی و دستور مصرف باید از برچسب، بدنه یا سند رسمی همان کالا بررسی شوند.</p></details><details><summary>اگر اطلاعات صفحه با بسته‌بندی تفاوت داشت چه کنم؟</summary><p>برچسب، بدنه و سند رسمی همان کالای تحویلی را ملاک قرار دهید و پیش از نصب یا مصرف موضوع را با کشاورز بیست تطبیق دهید.</p></details><details><summary>برای خرید چه اطلاعاتی همراه داشته باشم؟</summary><p>مدل یا نام دقیق کالا، عکس محصول فعلی و اطلاعات مرتبط با پروژه یا مزرعه کمک می‌کند تطبیق دقیق‌تری انجام شود.</p></details><h2>جمع‌بندی</h2><p>هدف این صفحه کمک به انتخاب درست $x است؛ مشخصات تأییدنشده، دوز، فشار، ترکیب یا سازگاری از روی حدس اضافه نمی‌شود و تصمیم نهایی باید بر پایه اطلاعات واقعی همان کالا باشد.</p></article>"
}
function WP([hashtable]$p){$body=$p|ConvertTo-Json -Depth 40 -Compress;return Invoke-RestMethod -Uri "$base/wp-json/keshavarz20-ops/v2/execute" -Method Post -Headers $wpHeaders -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 180}
function Inspect([int]$id){$r=WP @{mode='inspect';resource='product';id=$id;changes=@{};query=@{};confirm=$false};if(!$r.ok -or $null -eq $r.before){throw "inspect failed $id"};return $r.before}
function ApplyP([int]$id,[hashtable]$c){$r=WP @{mode='apply';resource='product';id=$id;changes=$c;query=@{};confirm=$true};if(!$r.ok){throw "apply failed $id : $(J $r)"}}
function ListP([int]$page){$r=WP @{mode='list';resource='product';query=@{status='any';per_page=100;page=$page};changes=@{};confirm=$false};if(!$r.ok){throw "list failed $page"};return $r}
function Term([int]$id){$r=WP @{mode='inspect';resource='product_tag';id=$id;changes=@{};query=@{};confirm=$false};if(!$r.ok -or $null -eq $r.before){throw "tag inspect failed $id"};return $r.before}
function EqIds($a,$b){$aa=@($a|ForEach-Object{[int]$_}|Sort-Object);$bb=@($b|ForEach-Object{[int]$_}|Sort-Object);return (J $aa) -eq (J $bb)}
$health=Invoke-RestMethod -Uri "$base/wp-json/keshavarz20-ops/v2/health" -Headers $wpHeaders -TimeoutSec 90;if(!$health.ok){throw 'Bridge health failed'}
$all=New-Object System.Collections.ArrayList;$page=1;$total=0;$pages=0
do{$l=ListP $page;if($page -eq 1){$total=[int]$l.total;$pages=[int]$l.total_pages};foreach($i in @($l.items)){[void]$all.Add($i)};$page++}while($page -le $pages)
if($all.Count -ne $total){throw "Universe mismatch $($all.Count)/$total"}
$delta=$total-$LOCKED_TOTAL;if($delta -lt 0 -or $delta -gt 30){throw "Unexpected delta $delta"}
$locked=@($all|Select-Object -Skip $delta -First $LOCKED_TOTAL);if($locked.Count -ne $LOCKED_TOTAL){throw 'Locked universe rebuild failed'}
$guard=@($locked|Select-Object -Skip 200 -First 50|ForEach-Object{[int]$_.id});if((J $guard) -ne (J $EXPECTED_B05)){throw "Batch05 guard mismatch delta=$delta"}
$targets=@($locked|Select-Object -Skip 900 -First 50|ForEach-Object{[int]$_.id});if($targets.Count -ne 50 -or (@($targets|Sort-Object -Unique)).Count -ne 50){throw 'Batch19 target resolution failed'}
$outDir=Join-Path $env:RUNNER_TEMP 'k20-batch19-v5';New-Item -ItemType Directory -Path $outDir -Force|Out-Null
$tagCache=@{};$rows=New-Object System.Collections.ArrayList;$errs=New-Object System.Collections.ArrayList
$stats=[ordered]@{updated=0;no_op=0;content_rewritten=0;content_legacy_cleaned=0;excerpt_updated=0;seo_updated=0;garbage_tags_removed=0;alt_updated=0;alt_present=0;alt_review=0;no_media=0;faq_present=0;drafts=0;published=0}
foreach($pid in $targets){
  $row=[ordered]@{scope='901-950';id=$pid;started_utc=(Get-Date).ToUniversalTime().ToString('o')}
  try{
    $before=Inspect $pid;$title=N $before.title;$row.title=$title;$row.status=$before.status;if($before.status -eq 'draft'){$stats.drafts++}elseif($before.status -eq 'publish'){$stats.published++}
    $bp=@{};foreach($k in $PROTECTED){$bp[$k]=$before.$k}
    $c=@{};$reasons=@()
    $f=N $before.yoast_focuskw;if(!$f -or (HasLegacy $f) -or (CCount $f) -gt 1 -or $f.Length -gt 110){$c.yoast_focuskw=$title;$reasons+='focuskw'}
    $st=N $before.yoast_title;if(!$st -or (HasLegacy $st) -or $st.Length -gt 95){$c.yoast_title="$(ShortTitle $title) | کشاورز بیست";$reasons+='yoast_title'}else{$cl=Clean ([string]$before.yoast_title);if($cl -ne [string]$before.yoast_title){$c.yoast_title=$cl;$reasons+='yoast_title_legacy'}}
    $m=N $before.yoast_metadesc;if(!$m -or (HasLegacy $m) -or (CCount $m) -gt 4 -or $m.Length -gt 210){$c.yoast_metadesc=Meta $title;$reasons+='yoast_metadesc'}
    $ex=[string]$before.excerpt;if(!$ex.Trim() -or $ex.Trim().Length -lt 40){$c.excerpt=Excerpt $title;$reasons+='excerpt'}else{$cl=Clean $ex;if($cl -ne $ex){$c.excerpt=$cl;$reasons+='excerpt_legacy'}}
    $co=[string]$before.content;if(!$co.Trim() -or $co.Trim().Length -lt 900){$c.content=Content $title;$reasons+='content_rewrite_short'}else{$cl=Clean $co;if($cl -ne $co){$c.content=$cl;$reasons+='content_legacy'}}
    $oldTags=@($before.tag_ids|ForEach-Object{[int]$_});$newTags=@();$removed=@()
    foreach($tid in $oldTags){if(!$tagCache.ContainsKey($tid)){try{$tagCache[$tid]=Term $tid}catch{$tagCache[$tid]=[pscustomobject]@{_error=$_.Exception.Message;name=''}}};$term=$tagCache[$tid];if($term._error){$newTags+=$tid;continue};$tn=N $term.name;$bad=(!$tn -or $tn.Length -gt 80 -or (CCount $tn) -ge 2 -or (HasLegacy $tn));if($bad){$removed+=[ordered]@{id=$tid;name=$term.name}}else{$newTags+=$tid}}
    if(!(EqIds $oldTags $newTags)){$c.tag_ids=$newTags;$reasons+='garbage_tags'}
    $row.reasons=$reasons;$row.changed_fields=@($c.Keys);$row.removed_tags=$removed
    if($c.Count -gt 0){ApplyP $pid $c;$stats.updated++;if($c.ContainsKey('content')){if($reasons -contains 'content_rewrite_short'){$stats.content_rewritten++}else{$stats.content_legacy_cleaned++}};if($c.ContainsKey('excerpt')){$stats.excerpt_updated++};if($c.ContainsKey('yoast_focuskw') -or $c.ContainsKey('yoast_title') -or $c.ContainsKey('yoast_metadesc')){$stats.seo_updated++};$stats.garbage_tags_removed+=$removed.Count;$row.result='PASS_UPDATED'}else{$stats.no_op++;$row.result='PASS_NO_OP'}
    $after=Inspect $pid
    $pd=@{};foreach($k in $PROTECTED){if((J $bp[$k]) -ne (J $after.$k)){$pd[$k]=@{before=$bp[$k];after=$after.$k}}};if($pd.Count){throw "Protected changed: $($pd.Keys -join ',')"}
    if(!(N $after.yoast_title)){throw 'missing yoast_title after readback'};if(!(N $after.yoast_focuskw)){throw 'missing focus after readback'};if(!(N $after.yoast_metadesc)){throw 'missing meta after readback'};if(([string]$after.excerpt).Trim().Length -lt 40){throw 'short excerpt after readback'};if(([string]$after.content).Trim().Length -lt 900){throw 'short content after readback'}
    foreach($field in @('yoast_title','yoast_focuskw','yoast_metadesc','excerpt','content')){if(HasLegacy ([string]$after.$field)){throw "legacy residue in $field"}}
    if($c.ContainsKey('tag_ids') -and !(EqIds $after.tag_ids $c.tag_ids)){throw 'tag readback mismatch'}
    $mid=[int]$after.featured_media;$alt='NO_MEDIA'
    if($mid -gt 0){try{$media=Invoke-RestMethod -Uri "$base/wp-json/wp/v2/media/$mid" -Headers $wpHeaders -TimeoutSec 90;$ea=N $media.alt_text;if($ea){$alt='ALT_PRESENT';$stats.alt_present++}elseif([int]$media.post -eq $pid){$payload=@{alt_text=$title}|ConvertTo-Json -Compress;$um=Invoke-RestMethod -Uri "$base/wp-json/wp/v2/media/$mid" -Method Post -Headers $wpHeaders -Body ([Text.Encoding]::UTF8.GetBytes($payload)) -TimeoutSec 90;if((N $um.alt_text) -ne $title){throw 'ALT mismatch'};$alt='ALT_UPDATED';$stats.alt_updated++}else{$alt='ALT_REVIEW_PARENT_MISMATCH';$stats.alt_review++}}catch{$alt='ALT_REVIEW_API_ERROR';$row.alt_error=$_.Exception.Message;$stats.alt_review++}}else{$stats.no_media++}
    $row.alt_status=$alt;$ac=[string]$after.content;if($ac -match '<details|پرسش‌های متداول'){$stats.faq_present++}
    $row.protected_ok=$true;$row.content_len_before=$co.Length;$row.content_len_after=$ac.Length;$row.excerpt_len_after=([string]$after.excerpt).Length;$row.yoast_focuskw=$after.yoast_focuskw;$row.yoast_title=$after.yoast_title;$row.yoast_metadesc=$after.yoast_metadesc;$row.category_ids=@($after.category_ids);$row.tag_ids=@($after.tag_ids);$row.featured_media=$after.featured_media;$row.finished_utc=(Get-Date).ToUniversalTime().ToString('o')
  } catch {$row.result='FAIL';$row.error=$_.Exception.Message;[void]$errs.Add([ordered]@{id=$pid;message=$_.Exception.Message})}
  [void]$rows.Add([pscustomobject]$row)
}
$passed=@($rows|Where-Object{$_.result -in @('PASS_UPDATED','PASS_NO_OP')}).Count
$ok=($rows.Count -eq 50 -and $passed -eq 50 -and $errs.Count -eq 0)
$summary=[ordered]@{status=$(if($ok){'COMPLETE_VERIFIED'}else{'INCOMPLETE'});ok=$ok;completed_utc=(Get-Date).ToUniversalTime().ToString('o');locked_universe_total=$LOCKED_TOTAL;live_total=$total;front_offset=$delta;scope='901-950';target_ids=$targets;requested=50;processed=$rows.Count;passed=$passed;errors=@($errs);stats=$stats;protected_fields=$PROTECTED;drafts_preserved=$true;site_write=$true;runner='Batch19 PowerShell V5 artifact-safe'}
$rows|ConvertTo-Json -Depth 40 | Set-Content -Path (Join-Path $outDir 'products.json') -Encoding UTF8
$summary|ConvertTo-Json -Depth 40 | Set-Content -Path (Join-Path $outDir 'summary.json') -Encoding UTF8
$summary|ConvertTo-Json -Depth 40
if(!$ok){exit 3}
