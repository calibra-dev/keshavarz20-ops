$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if ([string]::IsNullOrWhiteSpace($env:WP_BASE_URL) -or
    [string]::IsNullOrWhiteSpace($env:WP_USERNAME) -or
    [string]::IsNullOrWhiteSpace($env:WP_APP_PASSWORD) -or
    [string]::IsNullOrWhiteSpace($env:GH_TOKEN) -or
    [string]::IsNullOrWhiteSpace($env:REPO)) {
    throw 'Required execution secrets/context are missing.'
}

$base = $env:WP_BASE_URL.TrimEnd('/')
$siteUri = [Uri]$base
$siteHost = $siteUri.Host
$auth = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$($env:WP_USERNAME):$($env:WP_APP_PASSWORD)"))
$wpHeaders = @{ Authorization = "Basic $auth"; Accept = 'application/json' }
$ghHeaders = @{
    Authorization = "Bearer $env:GH_TOKEN"
    Accept = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2022-11-28'
    'User-Agent' = 'keshavarz20-indexnow-v4'
}

function Invoke-WpJson {
    param([string]$Method, [string]$Path, [object]$Body = $null)
    $uri = "$base/wp-json/$($Path.TrimStart('/'))"
    if ($null -eq $Body) {
        return Invoke-RestMethod -Uri $uri -Method $Method -Headers $wpHeaders -TimeoutSec 120
    }
    $json = $Body | ConvertTo-Json -Depth 30 -Compress
    return Invoke-RestMethod -Uri $uri -Method $Method -Headers $wpHeaders -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json)) -TimeoutSec 180
}

function Invoke-BasicWebRequest {
    param(
        [string]$Uri,
        [string]$Method = 'Get',
        [hashtable]$Headers = $null,
        [string]$ContentType = $null,
        [byte[]]$Body = $null,
        [int]$TimeoutSec = 90
    )
    $p = @{
        Uri = $Uri
        Method = $Method
        MaximumRedirection = 5
        TimeoutSec = $TimeoutSec
        UseBasicParsing = $true
    }
    if ($null -ne $Headers) { $p.Headers = $Headers }
    if (-not [string]::IsNullOrWhiteSpace($ContentType)) { $p.ContentType = $ContentType }
    if ($null -ne $Body) { $p.Body = $Body }
    return Invoke-WebRequest @p
}

function Get-WebProbe {
    param([string]$Uri, [int]$TimeoutSec = 60)
    $o = [ordered]@{ http_code = 0; body = ''; error = '' }
    try {
        $r = Invoke-BasicWebRequest -Uri $Uri -Method Get -TimeoutSec $TimeoutSec
        $o.http_code = [int]$r.StatusCode
        $o.body = [string]$r.Content
    } catch {
        if ($_.Exception.Response) { try { $o.http_code = [int]$_.Exception.Response.StatusCode } catch {} }
        $o.error = $_.Exception.Message
    }
    return $o
}

function Put-GitHubTextFile {
    param([string]$Path, [string]$Text, [string]$Message)
    $encodedPath = (($Path -split '/') | ForEach-Object { [Uri]::EscapeDataString($_) }) -join '/'
    $apiUrl = "https://api.github.com/repos/$env:REPO/contents/$encodedPath"
    $existingSha = $null
    try {
        $existing = Invoke-RestMethod -Method Get -Uri "$($apiUrl)?ref=main" -Headers $ghHeaders -TimeoutSec 60
        $existingSha = [string]$existing.sha
    } catch {
        if (-not ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404)) { throw }
    }
    $payload = [ordered]@{
        message = $Message
        content = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Text))
        branch = 'main'
    }
    if (-not [string]::IsNullOrWhiteSpace($existingSha)) { $payload.sha = $existingSha }
    Invoke-RestMethod -Method Put -Uri $apiUrl -Headers $ghHeaders -ContentType 'application/json' -Body ($payload | ConvertTo-Json -Depth 10) -TimeoutSec 90 | Out-Null
}

function Get-GitHubTextFile {
    param([string]$Path, [string]$Ref)
    $encodedPath = (($Path -split '/') | ForEach-Object { [Uri]::EscapeDataString($_) }) -join '/'
    $apiUrl = "https://api.github.com/repos/$env:REPO/contents/$encodedPath?ref=$([Uri]::EscapeDataString($Ref))"
    $obj = Invoke-RestMethod -Method Get -Uri $apiUrl -Headers $ghHeaders -TimeoutSec 60
    return [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String(($obj.content -replace '\s','')))
}

function Is-PrivateOrUtilityUrl {
    param([string]$Url)
    try { $u = [Uri]$Url } catch { return $true }
    if ($u.Host -ine $siteHost -or @('http','https') -notcontains $u.Scheme) { return $true }
    $p = $u.AbsolutePath.ToLowerInvariant()
    $blocked = @('/wp-admin','/wp-login','/my-account','/account','/cart','/checkout','/wc-api')
    foreach ($prefix in $blocked) {
        if ($p -eq $prefix -or $p.StartsWith("$prefix/")) { return $true }
    }
    return $false
}

function Get-CanonicalState {
    param([string]$Url)
    $o = [ordered]@{ url=$Url; http_code=0; canonical=''; noindex=$false; ok=$false }
    $p = Get-WebProbe -Uri $Url -TimeoutSec 60
    $o.http_code = [int]$p.http_code
    if ($o.http_code -ne 200) { return $o }
    $html = [string]$p.body
    $m = [regex]::Match($html, '<link[^>]+rel=["'']canonical["''][^>]+href=["'']([^"'']+)["'']', 'IgnoreCase')
    if (-not $m.Success) { $m = [regex]::Match($html, '<link[^>]+href=["'']([^"'']+)["''][^>]+rel=["'']canonical["'']', 'IgnoreCase') }
    if ($m.Success) { $o.canonical = $m.Groups[1].Value }
    $robotsMeta = [regex]::Match($html, '<meta[^>]+name=["'']robots["''][^>]+content=["'']([^"'']+)["'']', 'IgnoreCase')
    if ($robotsMeta.Success -and $robotsMeta.Groups[1].Value.ToLowerInvariant().Contains('noindex')) { $o.noindex = $true }
    $o.ok = ($o.http_code -eq 200 -and -not $o.noindex -and ($o.canonical.TrimEnd('/') -eq $Url.TrimEnd('/')))
    return $o
}

$stage = 'initializing'
$requestPath = if ([string]::IsNullOrWhiteSpace($env:INDEXNOW_REQUEST_PATH)) { 'indexnow-ops/2026-09-08-bootstrap.json' } else { $env:INDEXNOW_REQUEST_PATH }
$name = [IO.Path]::GetFileNameWithoutExtension($requestPath)
$result = [ordered]@{
    ok = $false
    site = $base
    execution_id = "run-$($env:GITHUB_RUN_ID)-attempt-$($env:GITHUB_RUN_ATTEMPT)"
    workflow_run_id = [string]$env:GITHUB_RUN_ID
    workflow_run_attempt = [string]$env:GITHUB_RUN_ATTEMPT
    request_file = $requestPath
    started_utc = [DateTime]::UtcNow.ToString('o')
    completed_utc = $null
    stage = $stage
    official_plugin_active = $false
    official_plugin_file = ''
    official_plugin_version = ''
    conflicting_indexnow_plugins = @()
    auto_submission = $false
    api_key_present = $false
    api_key_marked_valid = $false
    key_file_http = 0
    key_file_verified = $false
    robots_http = 0
    robots_sitemap_declared = $false
    robots_global_block = $false
    sitemap_index_http = 0
    sitemaps_seen = 0
    sitemap_sources = @()
    discovered_urls = 0
    excluded_urls = 0
    submitted_urls = 0
    batches = @()
    representative_checks = @()
    errors = @()
}

function Save-Evidence {
    param([bool]$Success)
    $result.ok = $Success
    $result.stage = $stage
    $result.completed_utc = [DateTime]::UtcNow.ToString('o')
    $suffix = if ($Success) { '' } else { '-failure' }
    $path = "indexnow-results/$name$suffix.json"
    Put-GitHubTextFile -Path $path -Text ($result | ConvertTo-Json -Depth 100) -Message (if ($Success) { "ops: record verified IndexNow result for $name" } else { "ops: record sanitized IndexNow failure for $name" })
    Write-Host "Evidence persisted: $path"
}

try {
    $stage = 'load-request'
    $ref = if ([string]::IsNullOrWhiteSpace($env:COMMIT_SHA)) { 'main' } else { $env:COMMIT_SHA }
    try { $requestJson = Get-GitHubTextFile -Path $requestPath -Ref $ref }
    catch { $requestJson = Get-GitHubTextFile -Path $requestPath -Ref 'main' }
    $config = $requestJson | ConvertFrom-Json
    if ($config.action -and $config.action -ne 'bootstrap') { throw "Unsupported action: $($config.action)" }

    $stage = 'verify-official-plugin'
    $plugins = @(Invoke-WpJson -Method 'GET' -Path 'wp/v2/plugins?context=edit&search=IndexNow')
    $plugin = $plugins | Where-Object { $_.plugin -like 'indexnow/*' -or $_.name -eq 'IndexNow' } | Select-Object -First 1
    if (-not $plugin) {
        $plugin = Invoke-WpJson -Method 'POST' -Path 'wp/v2/plugins' -Body @{ slug='indexnow'; status='active' }
    } elseif ([string]$plugin.status -ne 'active') {
        $plugin = Invoke-WpJson -Method 'POST' -Path ("wp/v2/plugins/$([string]$plugin.plugin)") -Body @{ status='active' }
    }
    $result.official_plugin_active = ([string]$plugin.status -eq 'active')
    $result.official_plugin_file = [string]$plugin.plugin
    $result.official_plugin_version = [string]$plugin.version
    if (-not $result.official_plugin_active) { throw 'Official Microsoft/Bing IndexNow plugin is not active.' }
    foreach ($p in $plugins) {
        $file = [string]$p.plugin
        $pn = [string]$p.name
        if ([string]$p.status -eq 'active' -and $file -ne $result.official_plugin_file -and ($file.ToLowerInvariant().Contains('indexnow') -or $pn.ToLowerInvariant().Contains('indexnow'))) {
            $result.conflicting_indexnow_plugins += $file
        }
    }
    if ($result.conflicting_indexnow_plugins.Count -gt 0) { throw 'A conflicting active IndexNow plugin was detected.' }

    $stage = 'verify-plugin-settings'
    $version = $result.official_plugin_version
    if ([string]::IsNullOrWhiteSpace($version)) { $version = '1.0.4' }
    $ns = "indexnow/v_$version"
    $keyState = Invoke-WpJson -Method 'GET' -Path "$ns/apiKey/"
    $apiKey = [string]$keyState.APIKey
    $result.api_key_present = -not [string]::IsNullOrWhiteSpace($apiKey)
    if (-not $result.api_key_present) { throw 'Official IndexNow plugin did not provide an API key.' }
    if (-not [bool]$keyState.hasAPIKey) {
        Invoke-WpJson -Method 'POST' -Path "$ns/apiKey/" -Body @{ APIKey=$apiKey } | Out-Null
        $keyState = Invoke-WpJson -Method 'GET' -Path "$ns/apiKey/"
    }
    $result.api_key_marked_valid = [bool]$keyState.hasAPIKey
    if (-not $result.api_key_marked_valid) { throw 'Official IndexNow API key is not marked valid.' }
    Invoke-WpJson -Method 'POST' -Path "$ns/automaticSubmission/" -Body @{ AutoSubmissionEnabled=$true } | Out-Null
    $settings = Invoke-WpJson -Method 'GET' -Path "$ns/apiSettings/"
    $result.auto_submission = [bool]$settings.AutoSubmissionEnabled
    if (-not $result.auto_submission) { throw 'IndexNow automatic submission did not enable.' }

    $stage = 'verify-key-file'
    $keyUrl = "$base/$apiKey.txt"
    $keyProbe = Get-WebProbe -Uri $keyUrl -TimeoutSec 60
    $result.key_file_http = [int]$keyProbe.http_code
    $result.key_file_verified = ($result.key_file_http -eq 200 -and ([string]$keyProbe.body).Trim() -eq $apiKey)
    if (-not $result.key_file_verified) { throw 'Public IndexNow key file verification failed.' }

    $stage = 'verify-robots'
    $robots = Get-WebProbe -Uri "$base/robots.txt" -TimeoutSec 60
    $result.robots_http = [int]$robots.http_code
    $robotsText = [string]$robots.body
    $result.robots_sitemap_declared = ($robotsText -match '(?im)^\s*Sitemap\s*:\s*https://keshavarz20\.com/sitemap_index\.xml\s*$')
    $result.robots_global_block = ($robotsText -match '(?ims)User-agent\s*:\s*\*.*?Disallow\s*:\s*/\s*(?:\r?\n|$)')
    if ($result.robots_http -ne 200) { throw "robots.txt returned HTTP $($result.robots_http)." }
    if (-not $result.robots_sitemap_declared) { throw 'robots.txt does not declare the Yoast sitemap index.' }
    if ($result.robots_global_block) { throw 'robots.txt globally blocks crawling.' }

    $stage = 'discover-sitemaps'
    $candidateSitemaps = @()
    if ($config.sitemaps) { $candidateSitemaps += @($config.sitemaps | ForEach-Object { [string]$_ }) }
    if ($candidateSitemaps.Count -eq 0) { $candidateSitemaps = @("$base/sitemap_index.xml") }
    $primaryProbe = Get-WebProbe -Uri "$base/sitemap_index.xml" -TimeoutSec 90
    $result.sitemap_index_http = [int]$primaryProbe.http_code
    if ($result.sitemap_index_http -lt 200 -or $result.sitemap_index_http -ge 300) { throw "Yoast sitemap index returned HTTP $($result.sitemap_index_http)." }

    $queue = New-Object System.Collections.Generic.Queue[string]
    foreach ($s in $candidateSitemaps) { if (-not [string]::IsNullOrWhiteSpace($s)) { $queue.Enqueue($s) } }
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    $urlSet = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    while ($queue.Count -gt 0) {
        if ($seen.Count -ge 200) { throw 'Sitemap recursion exceeded the 200-source safety limit.' }
        $sitemapUrl = $queue.Dequeue()
        if (-not $seen.Add($sitemapUrl)) { continue }
        $probe = Get-WebProbe -Uri $sitemapUrl -TimeoutSec 90
        $src = [ordered]@{ url=$sitemapUrl; http_code=[int]$probe.http_code; root=''; loc_count=0; urls_added=0; error='' }
        if ($src.http_code -ne 200 -or [string]::IsNullOrWhiteSpace([string]$probe.body)) {
            $src.error = if ($probe.error) { [string]$probe.error } else { "HTTP $($src.http_code)" }
            $result.sitemap_sources += $src
            throw "Sitemap source failed: $sitemapUrl (HTTP $($src.http_code))."
        }
        try { [xml]$xml = [string]$probe.body } catch {
            $src.error = 'Invalid XML'
            $result.sitemap_sources += $src
            throw "Invalid sitemap XML: $sitemapUrl"
        }
        $root = [string]$xml.DocumentElement.LocalName
        $src.root = $root
        $nodes = @($xml.SelectNodes("//*[local-name()='loc']"))
        $src.loc_count = $nodes.Count
        $before = $urlSet.Count
        if ($root -eq 'sitemapindex') {
            foreach ($node in $nodes) {
                $child = ([string]$node.InnerText).Trim()
                if ([string]::IsNullOrWhiteSpace($child)) { continue }
                try { $cu = [Uri]$child } catch { continue }
                if ($cu.Host -ieq $siteHost -and @('http','https') -contains $cu.Scheme) { $queue.Enqueue($child) }
            }
        } elseif ($root -eq 'urlset') {
            foreach ($node in $nodes) {
                $u = ([string]$node.InnerText).Trim()
                if ([string]::IsNullOrWhiteSpace($u)) { continue }
                if (Is-PrivateOrUtilityUrl -Url $u) { $result.excluded_urls++; continue }
                $urlSet.Add($u) | Out-Null
            }
        } else {
            $src.error = "Unexpected XML root: $root"
            $result.sitemap_sources += $src
            throw "Unexpected sitemap root '$root' at $sitemapUrl"
        }
        $src.urls_added = $urlSet.Count - $before
        $result.sitemap_sources += $src
    }
    $result.sitemaps_seen = $seen.Count

    if ($config.priority_urls) {
        foreach ($u0 in @($config.priority_urls)) {
            $u = [string]$u0
            if (-not (Is-PrivateOrUtilityUrl -Url $u)) {
                $p = Get-WebProbe -Uri $u -TimeoutSec 60
                if ([int]$p.http_code -eq 200) { $urlSet.Add($u) | Out-Null }
            }
        }
    }
    $urls = @($urlSet) | Sort-Object
    $result.discovered_urls = $urls.Count
    if ($result.discovered_urls -le 0) { throw 'No canonical public same-host URLs were discovered.' }

    $stage = 'submit-indexnow'
    for ($i = 0; $i -lt $urls.Count; $i += 10000) {
        $last = [Math]::Min($i + 9999, $urls.Count - 1)
        $batchUrls = @($urls[$i..$last])
        $payload = @{
            host = $siteHost
            key = $apiKey
            keyLocation = $keyUrl
            urlList = $batchUrls
        } | ConvertTo-Json -Depth 6 -Compress
        $batchNo = [int]($i / 10000) + 1
        $batchResult = [ordered]@{ batch=$batchNo; url_count=$batchUrls.Count; http_code=0; ok=$false; error='' }
        try {
            $r = Invoke-BasicWebRequest -Uri 'https://api.indexnow.org/indexnow' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($payload)) -TimeoutSec 180
            $batchResult.http_code = [int]$r.StatusCode
        } catch {
            if ($_.Exception.Response) { try { $batchResult.http_code = [int]$_.Exception.Response.StatusCode } catch {} }
            $batchResult.error = $_.Exception.Message
        }
        $batchResult.ok = (@(200,202) -contains [int]$batchResult.http_code)
        $result.batches += $batchResult
        if (-not $batchResult.ok) { throw "IndexNow batch $batchNo failed with HTTP $($batchResult.http_code)." }
        $result.submitted_urls += $batchUrls.Count
    }
    if ($result.submitted_urls -ne $result.discovered_urls) { throw "Submitted/discovered mismatch: $($result.submitted_urls)/$($result.discovered_urls)." }

    $stage = 'independent-post-run-recheck'
    $keyAfter = Get-WebProbe -Uri $keyUrl -TimeoutSec 60
    if ([int]$keyAfter.http_code -ne 200 -or ([string]$keyAfter.body).Trim() -ne $apiKey) { throw 'Post-run key-file recheck failed.' }
    $robotsAfter = Get-WebProbe -Uri "$base/robots.txt" -TimeoutSec 60
    if ([int]$robotsAfter.http_code -ne 200) { throw 'Post-run robots.txt recheck failed.' }
    $sitemapAfter = Get-WebProbe -Uri "$base/sitemap_index.xml" -TimeoutSec 90
    if ([int]$sitemapAfter.http_code -ne 200 -or [string]::IsNullOrWhiteSpace([string]$sitemapAfter.body)) { throw 'Post-run Yoast sitemap recheck failed.' }
    try { [xml]$null = [string]$sitemapAfter.body } catch { throw 'Post-run Yoast sitemap is not valid XML.' }
    $settingsAfter = Invoke-WpJson -Method 'GET' -Path "$ns/apiSettings/"
    if (-not [bool]$settingsAfter.AutoSubmissionEnabled) { throw 'Automatic submission became disabled after bootstrap.' }

    $representatives = @()
    if ($config.priority_urls) { $representatives += @($config.priority_urls | Select-Object -First 8 | ForEach-Object { [string]$_ }) }
    if ($representatives.Count -eq 0) { $representatives = @("$base/") }
    foreach ($u in $representatives) { $result.representative_checks += (Get-CanonicalState -Url $u) }
    $failedRepresentative = @($result.representative_checks | Where-Object { -not $_.ok })
    if ($failedRepresentative.Count -gt 0) { throw "$($failedRepresentative.Count) representative URL crawl/canonical checks failed." }

    $stage = 'complete'
    Save-Evidence -Success $true
    Write-Host "INDEXNOW_VERIFIED_BOOTSTRAP_OK discovered=$($result.discovered_urls) submitted=$($result.submitted_urls) batches=$($result.batches.Count)"
} catch {
    $msg = $_.Exception.Message
    $result.errors += [ordered]@{ stage=$stage; message=$msg }
    Write-Error "INDEXNOW_BOOTSTRAP_FAILED stage=$stage error=$msg"
    try { Save-Evidence -Success $false } catch { Write-Warning "Could not persist sanitized failure evidence: $($_.Exception.Message)" }
    throw
}
