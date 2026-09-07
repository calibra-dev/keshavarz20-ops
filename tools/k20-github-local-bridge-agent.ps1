param(
    [string]$ConfigPath = "$env:ProgramData\Keshavarz20Bridge\config.json",
    [switch]$Once
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$AgentVersion = '3.0.6'

function ConvertFrom-ProtectedString {
    param([Parameter(Mandatory=$true)][string]$Protected)
    $secure = ConvertTo-SecureString $Protected
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}

function Write-AgentLog {
    param([string]$Message, [string]$Level = 'INFO')
    $dir = Split-Path -Parent $ConfigPath
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    $line = "{0} [{1}] {2}" -f ([DateTime]::UtcNow.ToString('o')), $Level, $Message
    Add-Content -LiteralPath (Join-Path $dir 'agent.log') -Value $line -Encoding UTF8
    Write-Host $line
}

function Invoke-GitHubJson {
    param(
        [Parameter(Mandatory=$true)][ValidateSet('GET','PUT')][string]$Method,
        [Parameter(Mandatory=$true)][string]$Uri,
        [Parameter(Mandatory=$true)][hashtable]$Headers,
        [object]$Body
    )
    $params = @{
        Method = $Method
        Uri = $Uri
        Headers = $Headers
        TimeoutSec = 60
        UseBasicParsing = $true
    }
    if ($null -ne $Body) {
        $params.ContentType = 'application/json'
        $params.Body = ($Body | ConvertTo-Json -Depth 50)
    }
    Invoke-RestMethod @params
}

function Get-GitHubContentFile {
    param([string]$Repo,[string]$Path,[string]$Ref,[hashtable]$Headers)
    $segments = ($Path -split '/') | ForEach-Object { [Uri]::EscapeDataString($_) }
    $encodedPath = $segments -join '/'
    $uri = "https://api.github.com/repos/$Repo/contents/$($encodedPath)?ref=$([Uri]::EscapeDataString($Ref))"
    Invoke-GitHubJson -Method GET -Uri $uri -Headers $Headers
}

function Test-GitHubPathExists {
    param([string]$Repo,[string]$Path,[string]$Ref,[hashtable]$Headers)
    try {
        $null = Get-GitHubContentFile -Repo $Repo -Path $Path -Ref $Ref -Headers $Headers
        return $true
    }
    catch {
        if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404) { return $false }
        throw
    }
}

function Put-GitHubTextFile {
    param(
        [string]$Repo,[string]$Path,[string]$Branch,[string]$Text,[string]$Message,[hashtable]$Headers
    )
    $segments = ($Path -split '/') | ForEach-Object { [Uri]::EscapeDataString($_) }
    $encodedPath = $segments -join '/'
    $uri = "https://api.github.com/repos/$Repo/contents/$encodedPath"
    $sha = $null
    try {
        $existing = Get-GitHubContentFile -Repo $Repo -Path $Path -Ref $Branch -Headers $Headers
        $sha = $existing.sha
    }
    catch {
        if (-not ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404)) { throw }
    }
    $payload = [ordered]@{
        message = $Message
        content = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Text))
        branch = $Branch
    }
    if ($sha) { $payload.sha = $sha }
    Invoke-GitHubJson -Method PUT -Uri $uri -Headers $Headers -Body $payload | Out-Null
}

function Invoke-BridgeRequest {
    param(
        [pscustomobject]$Config,
        [hashtable]$GhHeaders,
        [string]$RequestPath,
        [string]$WpPassword
    )

    $name = [IO.Path]::GetFileNameWithoutExtension($RequestPath)
    $resultPath = "$($Config.result_dir)/$name.json"

    if (Test-GitHubPathExists -Repo $Config.repo -Path $resultPath -Ref $Config.branch -Headers $GhHeaders) {
        Write-AgentLog "Skipping already processed request: $RequestPath"
        return
    }

    Write-AgentLog "Loading request: $RequestPath"

    $requestFile = Get-GitHubContentFile `
        -Repo $Config.repo `
        -Path $RequestPath `
        -Ref $Config.branch `
        -Headers $GhHeaders

    $requestJson = [Text.Encoding]::UTF8.GetString(
        [Convert]::FromBase64String(
            ($requestFile.content -replace '\s','')
        )
    )

    try {
        $requestObject = $requestJson | ConvertFrom-Json
    }
    catch {
        throw "Request is not valid JSON: $RequestPath"
    }

    if (-not $requestObject.mode) {
        throw "Request has no mode: $RequestPath"
    }

    $endpoint = "$($Config.wp_base_url.TrimEnd('/'))/wp-json/keshavarz20-ops/v2/execute"

    $cleanWpPassword = [regex]::Replace(
        $WpPassword,
        '[\x00-\x20\x7F]',
        ''
    )

    if ([string]::IsNullOrWhiteSpace($cleanWpPassword)) {
        throw 'Stored WordPress Application Password is empty.'
    }

    $tempJson = Join-Path `
        $env:TEMP `
        ("k20-bridge-" + [Guid]::NewGuid().ToString('N') + ".json")

    $httpCode = 0
    $responseBody = '{}'
    $curlExit = -1

    try {
        [IO.File]::WriteAllText(
            $tempJson,
            $requestJson,
            (New-Object Text.UTF8Encoding($false))
        )

        $curlConfig = @"
url = "$endpoint"
request = "POST"
user = "$($Config.wp_username):$cleanWpPassword"
header = "Content-Type: application/json"
header = "Expect:"
data-binary = "@$tempJson"
http1.1
connect-timeout = 15
max-time = 180
silent
show-error
write-out = "\n__K20_HTTP_CODE__:%{http_code}"
"@

        $curlPath = $tempJson -replace '\\','/'
        $curlConfig = $curlConfig.Replace($tempJson, $curlPath)

        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = 'curl.exe'
        $psi.Arguments = '--config -'
        $psi.UseShellExecute = $false
        $psi.RedirectStandardInput = $true
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.CreateNoWindow = $true

        $curlProcess = New-Object System.Diagnostics.Process
        $curlProcess.StartInfo = $psi

        [void]$curlProcess.Start()

        $curlProcess.StandardInput.Write($curlConfig)
        $curlProcess.StandardInput.Close()

        $stdout = $curlProcess.StandardOutput.ReadToEnd()
        $stderr = $curlProcess.StandardError.ReadToEnd()

        $curlProcess.WaitForExit()

        $curlExit = $curlProcess.ExitCode
        $combined = $stdout

        if (
            $combined.IndexOf('__K20_HTTP_CODE__:') -lt 0 -and
            -not [string]::IsNullOrWhiteSpace($stderr)
        ) {
            $combined = ($stdout + "`n" + $stderr).Trim()
        }

        $curlProcess.Dispose()

        $marker = '__K20_HTTP_CODE__:'
        $markerPos = $combined.LastIndexOf($marker)

        if ($markerPos -ge 0) {
            $responseBody = $combined.Substring(0, $markerPos).Trim()

            $codeText = $combined.Substring(
                $markerPos + $marker.Length
            ).Trim()

            $parsedCode = 0
            if ([int]::TryParse($codeText, [ref]$parsedCode)) {
                $httpCode = $parsedCode
            }
        }
        else {
            $responseBody = @{
                error = 'curl did not return an HTTP status marker'
                curl_exit_code = $curlExit
                output = $combined
            } | ConvertTo-Json -Compress
        }
    }
    catch {
        $responseBody = @{
            error = $_.Exception.Message
            curl_exit_code = $curlExit
        } | ConvertTo-Json -Compress
    }
    finally {
        if (Test-Path -LiteralPath $tempJson) {
            Remove-Item -LiteralPath $tempJson -Force -ErrorAction SilentlyContinue
        }
        Remove-Variable cleanWpPassword -ErrorAction SilentlyContinue
    }

    try {
        $parsedResponse = $responseBody | ConvertFrom-Json
    }
    catch {
        $parsedResponse = @{ raw = $responseBody }
    }

    $resultObject = [ordered]@{
        agent_version = $AgentVersion
        processed_at_utc = [DateTime]::UtcNow.ToString('o')
        http_code = $httpCode
        curl_exit_code = $curlExit
        request_file = $RequestPath
        response = $parsedResponse
    }

    $resultJson = $resultObject | ConvertTo-Json -Depth 100

    Put-GitHubTextFile `
        -Repo $Config.repo `
        -Path $resultPath `
        -Branch $Config.branch `
        -Text $resultJson `
        -Message "ops: record local Bridge v3 result for $name" `
        -Headers $GhHeaders

    Write-AgentLog "Result recorded: $resultPath (HTTP $httpCode)"

    if ($httpCode -lt 200 -or $httpCode -ge 300) {
        Write-AgentLog "Bridge request returned HTTP ${httpCode}: $RequestPath" 'ERROR'
    }
}

function Invoke-AgentCycle {
    param([pscustomobject]$Config,[hashtable]$GhHeaders,[string]$WpPassword)
    $dirPath = $Config.queue_dir
    $segments = ($dirPath -split '/') | ForEach-Object { [Uri]::EscapeDataString($_) }
    $encodedDir = $segments -join '/'
    $uri = "https://api.github.com/repos/$($Config.repo)/contents/$($encodedDir)?ref=$([Uri]::EscapeDataString($Config.branch))"

    try {
        $items = Invoke-GitHubJson -Method GET -Uri $uri -Headers $GhHeaders
    }
    catch {
        if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404) {
            Write-AgentLog "Queue directory does not exist yet: $dirPath"
            return
        }
        throw
    }

    $requests = @(
        $items |
        Where-Object { $_.type -eq 'file' -and $_.name.EndsWith('.json') } |
        Sort-Object name
    )

    foreach ($item in $requests) {
        Invoke-BridgeRequest `
            -Config $Config `
            -GhHeaders $GhHeaders `
            -RequestPath $item.path `
            -WpPassword $WpPassword
    }
}

if (-not (Test-Path -LiteralPath $ConfigPath)) {
    throw "Config file not found: $ConfigPath. Run install-k20-local-bridge.ps1 first."
}

$config = Get-Content -Raw -LiteralPath $ConfigPath | ConvertFrom-Json
$ghToken = ConvertFrom-ProtectedString -Protected $config.github_token_protected
$ghToken = [regex]::Replace($ghToken, '[\x00-\x20\x7F]', '')
if ([string]::IsNullOrWhiteSpace($ghToken) -or -not $ghToken.StartsWith('github_pat_')) {
    throw 'Stored GitHub fine-grained token is invalid after sanitization. Re-run the installer with a valid token.'
}
$wpPassword = ConvertFrom-ProtectedString -Protected $config.wp_app_password_protected
$ghHeaders = @{
    Authorization = "Bearer $ghToken"
    Accept = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2022-11-28'
    'User-Agent' = 'keshavarz20-local-bridge-v3'
}

Write-AgentLog "Keshavarz20 local GitHub bridge v$AgentVersion started. Repo=$($config.repo), queue=$($config.queue_dir)"

while ($true) {
    try {
        Invoke-AgentCycle -Config $config -GhHeaders $ghHeaders -WpPassword $wpPassword
    }
    catch {
        Write-AgentLog $_.Exception.Message 'ERROR'
    }

    if ($Once) { break }
    $sleep = [Math]::Max([int]$config.poll_seconds, 10)
    Start-Sleep -Seconds $sleep
}
