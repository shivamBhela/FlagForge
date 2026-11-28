param(
    [ValidateSet("Core", "Dashboard", "Observability", "Full")]
    [string]$Profile = "Core"
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

function New-HexSecret([int]$ByteCount = 32) {
    $bytes = New-Object byte[] $ByteCount
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    return (($bytes | ForEach-Object { $_.ToString("x2") }) -join "")
}

function New-FernetKey {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    return [Convert]::ToBase64String($bytes).TrimEnd("=").Replace("+", "-").Replace("/", "_") + "="
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker CLI is not installed or is not on PATH. Install Docker Desktop from https://docs.docker.com/desktop/setup/install/windows-install/."
}
docker info --format "Docker Engine {{.ServerVersion}} ({{.OSType}})" | Write-Host
if ($LASTEXITCODE -ne 0) {
    throw "Docker Engine is unavailable. Start Docker Desktop and wait until 'docker info' reports a Server section."
}

$existingEnvItem = Get-Item -LiteralPath ".env" -Force -ErrorAction SilentlyContinue
if ($existingEnvItem) {
    if (($existingEnvItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        throw "Refusing to read or replace .env because it is a symbolic link or reparse point."
    }
    if ($existingEnvItem.PSIsContainer) {
        throw "Refusing to use .env because that path is a directory."
    }
}

if (-not (Test-Path -LiteralPath ".env")) {
    $postgresPassword = New-HexSecret 24
    $flagsmithPostgresPassword = New-HexSecret 24
    $settings = [ordered]@{
        APP_ENV = "development"
        APP_NAME = "FlagForge API"
        APP_SECRET_KEY = New-HexSecret 32
        ENCRYPTION_KEY = New-FernetKey
        API_PORT = "8000"
        WEB_PORT = "3000"
        DEMO_APP_PORT = "8080"
        WEB_BASE_URL = "http://localhost:3000"
        API_BASE_URL = "http://localhost:8000"
        DATABASE_URL = "postgresql+asyncpg://flagforge:$postgresPassword@postgres:5432/flagforge"
        POSTGRES_DB = "flagforge"
        POSTGRES_USER = "flagforge"
        POSTGRES_PASSWORD = $postgresPassword
        POSTGRES_PORT = "5433"
        REDIS_URL = "redis://redis:6379/0"
        REDIS_PORT = "6380"
        FLAGSMITH_BASE_URL = "http://flagsmith:8000/api/v1"
        FLAGSMITH_ALLOWED_HOSTS = '["flagsmith"]'
        FLAGSMITH_PORT = "8081"
        FLAGSMITH_DOMAIN = "localhost:8081"
        FLAGSMITH_IMAGE = "docker.flagsmith.com/flagsmith/flagsmith:2.295.2@sha256:48905c664152d8ae2c843ec9cee72ff197e7caff6e91b959bb851a235915ea35"
        FLAGSMITH_POSTGRES_PASSWORD = $flagsmithPostgresPassword
        FLAGSMITH_DJANGO_SECRET_KEY = New-HexSecret 48
        FLAGSMITH_WAREHOUSE_CREDENTIALS_SECRET = New-HexSecret 48
        FLAGSMITH_ENVIRONMENT_KEY = ""
        GITHUB_APP_ID = ""
        GITHUB_APP_PRIVATE_KEY = ""
        GITHUB_WEBHOOK_SECRET = ""
        OTEL_EXPORTER_OTLP_ENDPOINT = "http://otel-collector:4318"
        OTEL_INGEST_TOKEN = New-HexSecret 32
        FLAGFORGE_TELEMETRY_ORGANIZATION_ID = ""
        FLAGFORGE_TELEMETRY_PROJECT_ID = ""
        FLAGFORGE_TELEMETRY_ENVIRONMENT = "staging"
        LLM_PROVIDER = ""
        LLM_API_KEY = ""
        LLM_MODEL = ""
        AUTO_ROLLBACK_DEFAULT = "false"
        MAX_ROLLBACK_ATTEMPTS = "2"
        ROLLBACK_COOLDOWN_SECONDS = "600"
    }
    $lines = foreach ($entry in $settings.GetEnumerator()) { "$($entry.Key)=$($entry.Value)" }
    [IO.File]::WriteAllLines((Join-Path $PSScriptRoot ".env"), [string[]]$lines, [Text.UTF8Encoding]::new($false))
    Write-Host "Created .env with generated local-only secrets. The file is gitignored."
} else {
    Write-Host "Using existing .env and preserving its configured values."
    $existingEnv = [System.Collections.Generic.List[string]]::new()
    $existingEnv.AddRange([string[]](Get-Content -LiteralPath ".env"))
    $configuredEnv = @{}
    foreach ($line in $existingEnv) {
        if ($line -match '^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$') {
            $configuredEnv[$matches[1]] = $matches[2].Trim('"').Trim("'")
        }
    }

    $candidateSecrets = [ordered]@{
        APP_SECRET_KEY = New-HexSecret 32
        ENCRYPTION_KEY = New-FernetKey
        POSTGRES_PASSWORD = New-HexSecret 24
        FLAGSMITH_POSTGRES_PASSWORD = New-HexSecret 24
        FLAGSMITH_DJANGO_SECRET_KEY = New-HexSecret 48
        FLAGSMITH_WAREHOUSE_CREDENTIALS_SECRET = New-HexSecret 48
        OTEL_INGEST_TOKEN = New-HexSecret 32
    }
    $resolvedSecrets = @{}
    foreach ($entry in $candidateSecrets.GetEnumerator()) {
        $existingValue = [string]$configuredEnv[$entry.Key]
        $valid = -not [string]::IsNullOrWhiteSpace($existingValue) -and $existingValue -notmatch 'GENERATE_WITH_SETUP_PS1'
        if ($entry.Key -eq "ENCRYPTION_KEY" -and $valid) {
            $valid = $existingValue -match '^[A-Za-z0-9_-]{43}=$'
        }
        $resolvedSecrets[$entry.Key] = if ($valid) { $existingValue } else { [string]$entry.Value }
    }

    $seenKeys = @{}
    $repairedLines = [System.Collections.Generic.List[string]]::new()
    foreach ($line in $existingEnv) {
        $rewritten = $line
        if ($line -match '^([A-Z0-9_]+)=(.*)$') {
            $key = $matches[1]
            $value = $matches[2]
            $seenKeys[$key] = $true
            if ($resolvedSecrets.ContainsKey($key) -and ($value -match 'GENERATE_WITH_SETUP_PS1' -or [string]::IsNullOrWhiteSpace($value))) {
                $rewritten = "$key=$($resolvedSecrets[$key])"
            } elseif ($key -eq "ENCRYPTION_KEY" -and $value -notmatch '^[A-Za-z0-9_-]{43}=$') {
                $rewritten = "$key=$($resolvedSecrets[$key])"
            } elseif ($key -eq "DATABASE_URL" -and $value -match 'GENERATE_WITH_SETUP_PS1') {
                $rewritten = "$key=$($value.Replace('GENERATE_WITH_SETUP_PS1', $resolvedSecrets['POSTGRES_PASSWORD']))"
            }
        }
        $repairedLines.Add($rewritten)
    }
    foreach ($key in $resolvedSecrets.Keys) {
        if (-not $seenKeys.ContainsKey($key)) { $repairedLines.Add("$key=$($resolvedSecrets[$key])") }
    }
    if ($repairedLines -match 'GENERATE_WITH_SETUP_PS1') {
        throw "A setup placeholder remains in .env. Existing configuration was preserved."
    }
    $destination = Join-Path $PSScriptRoot ".env"
    $temporary = Join-Path $PSScriptRoot (".env." + [Guid]::NewGuid().ToString("N") + ".tmp")
    try {
        [IO.File]::WriteAllLines($temporary, [string[]]$repairedLines, [Text.UTF8Encoding]::new($false))
        [IO.File]::Replace($temporary, $destination, $null)
    } catch {
        if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
        throw "Could not safely repair generated-only values in .env. Existing configuration was preserved. $($_.Exception.Message)"
    }
    Write-Host "Generated-only local secrets are present; existing valid values were preserved."
}

$configuredEnv = @{}
foreach ($line in (Get-Content -LiteralPath ".env")) {
    if ($line -match '^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$') {
        $configuredEnv[$matches[1]] = $matches[2].Trim('"')
    }
}
function Get-ConfiguredPort([string]$Name, [int]$Default) {
    $value = $configuredEnv[$Name]
    if ($value -match '^\d+$') { return [int]$value }
    return $Default
}

$ports = @(
    (Get-ConfiguredPort "API_PORT" 8000),
    (Get-ConfiguredPort "FLAGSMITH_PORT" 8081),
    (Get-ConfiguredPort "POSTGRES_PORT" 5433),
    (Get-ConfiguredPort "REDIS_PORT" 6380)
)
if ($Profile -in @("Dashboard", "Full")) { $ports += Get-ConfiguredPort "WEB_PORT" 3000 }
if ($Profile -in @("Observability", "Full")) {
    $ports += Get-ConfiguredPort "DEMO_APP_PORT" 8080
    $ports += @(13133, 4317, 4318, 8889)
}
$listeners = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $ports -contains $_.LocalPort } |
    Select-Object -ExpandProperty LocalPort -Unique
if ($listeners) {
    throw "Required FlagForge host ports are already in use: $($listeners -join ', '). Existing listeners were left untouched. Change the corresponding port values in .env and rerun setup.ps1."
}

docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw "Docker Compose configuration is invalid. Review .env and docker-compose.yml." }

if ($Profile -eq "Core") {
    docker compose up --build -d
} elseif ($Profile -eq "Dashboard") {
    docker compose --profile dashboard up --build -d
} elseif ($Profile -eq "Observability") {
    docker compose --profile observability up --build -d
} else {
    docker compose --profile dashboard --profile observability up --build -d
}
if ($LASTEXITCODE -ne 0) { throw "Docker Compose startup failed. Inspect 'docker compose ps -a' and service logs; existing data was not removed." }

& (Join-Path $PSScriptRoot "scripts\health-check.ps1") -Profile $Profile
if ($LASTEXITCODE -ne 0) { throw "The stack started but did not pass all health checks. See the service evidence printed above." }

Write-Host "Flagsmith: http://localhost:8081"
if ($Profile -in @("Dashboard", "Full")) { Write-Host "FlagForge: http://localhost:3000" }
Write-Host "FlagForge API docs: http://localhost:8000/api/v1/docs"
if ($Profile -in @("Observability", "Full")) { Write-Host "Demo application: http://localhost:8080" }
