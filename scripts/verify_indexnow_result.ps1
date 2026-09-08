param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Path
)

$ErrorActionPreference = 'Stop'
$allowedCodes = @(200, 202)
$secretKeys = @(
    'key', 'api_key', 'apikey', 'password', 'wp_app_password',
    'wp_password', 'token', 'gh_token', 'authorization'
)

function Fail([string]$Message) {
    throw $Message
}

function Test-SecretFields {
    param(
        [Parameter(Mandatory = $true)]$Value,
        [string]$JsonPath = '$'
    )

    if ($null -eq $Value) { return }

    if ($Value -is [System.Management.Automation.PSCustomObject]) {
        foreach ($property in $Value.PSObject.Properties) {
            $name = [string]$property.Name
            if ($secretKeys -contains $name.Trim().ToLowerInvariant()) {
                Fail "secret-like field is not allowed in durable evidence: $JsonPath.$name"
            }
            Test-SecretFields -Value $property.Value -JsonPath "$JsonPath.$name"
        }
        return
    }

    if (($Value -is [System.Collections.IEnumerable]) -and -not ($Value -is [string])) {
        $index = 0
        foreach ($item in $Value) {
            Test-SecretFields -Value $item -JsonPath "$JsonPath[$index]"
            $index++
        }
    }
}

function Require-True {
    param($Data, [string]$Name)
    $property = $Data.PSObject.Properties[$Name]
    if ($null -eq $property -or $property.Value -ne $true) {
        Fail "$Name must be true"
    }
}

try {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        Fail "result file not found: $Path"
    }

    $data = Get-Content -Raw -LiteralPath $Path -Encoding UTF8 | ConvertFrom-Json
    if ($null -eq $data) { Fail 'top-level JSON must be an object' }

    Test-SecretFields -Value $data

    Require-True $data 'ok'
    Require-True $data 'official_plugin_active'
    Require-True $data 'auto_submission'
    Require-True $data 'api_key_present'
    Require-True $data 'api_key_marked_valid'
    Require-True $data 'key_file_verified'

    $site = ([string]$data.site).TrimEnd('/')
    if ($site -ne 'https://keshavarz20.com') { Fail "unexpected site: $site" }

    if ([int]$data.key_file_http -ne 200) { Fail 'key_file_http must be 200' }
    if ([int]$data.robots_http -ne 200) { Fail 'robots_http must be 200' }

    $sitemapHttp = [int]$data.sitemap_index_http
    if ($sitemapHttp -lt 200 -or $sitemapHttp -ge 300) {
        Fail "sitemap_index_http must be 2xx, got $sitemapHttp"
    }

    $discovered = [int]$data.discovered_urls
    $submitted = [int]$data.submitted_urls
    if ($discovered -le 0) { Fail 'discovered_urls must be greater than zero' }
    if ($submitted -le 0) { Fail 'submitted_urls must be greater than zero' }
    if ($submitted -ne $discovered) {
        Fail "submitted_urls ($submitted) must equal discovered_urls ($discovered)"
    }

    $batches = @($data.batches)
    if ($batches.Count -eq 0) { Fail 'batches must be a non-empty list' }

    $batchTotal = 0
    $codes = @()
    $index = 0
    foreach ($batch in $batches) {
        $index++
        if ($batch.ok -ne $true) { Fail "batch $index ok must be true" }
        $code = [int]$batch.http_code
        if ($allowedCodes -notcontains $code) {
            Fail "batch $index HTTP code must be 200 or 202, got $code"
        }
        $count = [int]$batch.url_count
        if ($count -le 0 -or $count -gt 10000) {
            Fail "batch $index url_count must be 1..10000, got $count"
        }
        if (-not [string]::IsNullOrEmpty([string]$batch.error)) {
            Fail "batch $index contains non-empty error: $($batch.error)"
        }
        $batchTotal += $count
        $codes += $code
    }

    if ($batchTotal -ne $submitted) {
        Fail "sum(batch.url_count) ($batchTotal) must equal submitted_urls ($submitted)"
    }

    $errors = @($data.errors)
    if ($errors.Count -gt 0) { Fail "errors must be empty for final evidence, got $($errors.Count) item(s)" }
    if ([string]::IsNullOrWhiteSpace([string]$data.completed_utc)) { Fail 'completed_utc is required' }

    [ordered]@{
        ok = $true
        site = $site
        discovered_urls = $discovered
        submitted_urls = $submitted
        batch_http_codes = $codes
        key_file_http = 200
        robots_http = 200
        sitemap_index_http = $sitemapHttp
        completed_utc = [string]$data.completed_utc
    } | ConvertTo-Json -Depth 10
    exit 0
}
catch {
    Write-Error "INVALID: $($_.Exception.Message)"
    exit 1
}
