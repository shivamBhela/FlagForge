$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$base = "http://localhost:8000/api/v1"
$workerStopped = $false
$demoAppRecreatedForQa = $false
$originalTelemetryEnvironment = @{
    OrganizationId = [Environment]::GetEnvironmentVariable("FLAGFORGE_TELEMETRY_ORGANIZATION_ID", "Process")
    ProjectId = [Environment]::GetEnvironmentVariable("FLAGFORGE_TELEMETRY_PROJECT_ID", "Process")
    EnvironmentName = [Environment]::GetEnvironmentVariable("FLAGFORGE_TELEMETRY_ENVIRONMENT", "Process")
}

try {
    docker compose stop worker | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not stop the isolated FlagForge worker container." }
    $workerStopped = $true

    $email = "e2e-qa-$([guid]::NewGuid().ToString('N'))@flagforge.io"
    $password = "QaOnly-$([guid]::NewGuid().ToString('N'))!"
    $null = Invoke-RestMethod -Method Post -Uri "$base/auth/register" -ContentType "application/json" -Body (@{
        email = $email; password = $password; full_name = "Isolated end-to-end QA"
    } | ConvertTo-Json)
    $auth = Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType "application/json" -Body (@{
        email = $email; password = $password
    } | ConvertTo-Json)
    $headers = @{ Authorization = "Bearer $($auth.access_token)" }

    $org = Invoke-RestMethod -Method Post -Uri "$base/organizations" -ContentType "application/json" -Headers $headers -Body (@{
        name = "FlagForge Isolated Worker and Telemetry QA"; slug = "qa-$([guid]::NewGuid().ToString('N').Substring(0, 12))"
    } | ConvertTo-Json)
    $project = Invoke-RestMethod -Method Post -Uri "$base/organizations/$($org.id)/projects" -ContentType "application/json" -Headers $headers -Body (@{
        name = "Staging Telemetry QA"; slug = "staging-qa"; description = "Isolated local acceptance test"; create_default_environments = $true
    } | ConvertTo-Json)
    $repository = Invoke-RestMethod -Method Post -Uri "$base/organizations/$($org.id)/repositories" -ContentType "application/json" -Headers $headers -Body (@{
        name = "restart-recovery"; repo_url = "https://github.com/Flagsmith/flagsmith-python-client"; language = "python"
    } | ConvertTo-Json)

    $job = Invoke-RestMethod -Method Post -Uri "$base/organizations/$($org.id)/jobs/repository-scan" -ContentType "application/json" -Headers $headers -Body (@{
        repository_id = $repository.id
    } | ConvertTo-Json)
    $pending = Invoke-RestMethod -Uri "$base/organizations/$($org.id)/jobs/$($job.id)" -Headers $headers
    if ($pending.status -ne "PENDING") { throw "Expected job to remain pending while worker is stopped." }

    docker compose up -d --no-deps worker | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not restart the isolated worker container." }
    $workerStopped = $false
    $deadline = (Get-Date).AddSeconds(25)
    do {
        Start-Sleep -Milliseconds 500
        $state = Invoke-RestMethod -Uri "$base/organizations/$($org.id)/jobs/$($job.id)" -Headers $headers
    } while (($state.status -in @("PENDING", "RUNNING")) -and (Get-Date) -lt $deadline)
    if ($state.status -ne "COMPLETED") { throw "Restart recovery did not complete (status $($state.status))." }

    $env:FLAGFORGE_TELEMETRY_ORGANIZATION_ID = $org.id
    $env:FLAGFORGE_TELEMETRY_PROJECT_ID = $project.id
    $env:FLAGFORGE_TELEMETRY_ENVIRONMENT = "staging"
    $demoAppRecreatedForQa = $true
    docker compose up -d --no-deps --force-recreate demo-app | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not configure the demo app for the isolated QA project." }
    Start-Sleep -Seconds 4
    for ($i = 0; $i -lt 5; $i++) {
        $response = Invoke-WebRequest -Uri "http://localhost:8080/checkout" -SkipHttpErrorCheck -TimeoutSec 5
        if ($response.StatusCode -ne 200) { throw "Successful demo checkout returned HTTP $($response.StatusCode)." }
    }
    $failed = Invoke-WebRequest -Uri "http://localhost:8080/checkout?fail=true" -SkipHttpErrorCheck -TimeoutSec 5
    if ($failed.StatusCode -ne 500) { throw "Controlled QA failure endpoint returned HTTP $($failed.StatusCode), expected 500." }
    for ($i = 0; $i -lt 70; $i++) {
        $null = Invoke-WebRequest -Uri "http://localhost:8080/checkout?user_id=qa-$i" -SkipHttpErrorCheck -TimeoutSec 5
    }

    $metricsUri = "$base/organizations/$($org.id)/telemetry/metrics?flag_key=checkout_v2_redesign&environment_name=staging"
    $metricsDeadline = (Get-Date).AddSeconds(30)
    do {
        $metrics = Invoke-RestMethod -Uri $metricsUri -Headers $headers
        if ($metrics.total_requests -ge 50 -and $metrics.error_count -ge 1 -and $metrics.has_latency_histogram) { break }
        Start-Sleep -Seconds 1
    } while ((Get-Date) -lt $metricsDeadline)
    if ($metrics.total_requests -lt 50 -or $metrics.error_count -lt 1 -or -not $metrics.has_latency_histogram) {
        throw "OTLP data was not fully persisted for the isolated staging project. Requests=$($metrics.total_requests), errors=$($metrics.error_count), histogram=$($metrics.has_latency_histogram)."
    }
    $risk = Invoke-RestMethod -Method Post -Uri "$base/organizations/$($org.id)/guardian/evaluate?flag_key=checkout_v2_redesign&environment_name=staging" -Headers $headers
    if ($risk.factors.telemetry_confidence -ne "SUFFICIENT") { throw "Risk Engine did not consume sufficient real QA telemetry." }
    Write-Output "WORKER_RESTART_RECOVERY=PASSED status=$($state.status) attempts=$($state.attempts) references=$($state.result.references_found)"
    Write-Output "OTLP_END_TO_END=PASSED requests=$($metrics.total_requests) successful=$($metrics.successful_requests) errors=$($metrics.error_count) error_rate=$($metrics.avg_error_rate) p95_ms=$($metrics.avg_p95_ms)"
    Write-Output "RISK_WITH_LIVE_OTEL=PASSED confidence=$($risk.factors.telemetry_confidence) band=$($risk.risk_band) score=$($risk.calculated_score)"
    Write-Output "QA_SCOPE=Isolated organization/project; Staging telemetry only; no Flagsmith flag mutation."
}
finally {
    $restoreFailed = $false
    foreach ($name in @("FLAGFORGE_TELEMETRY_ORGANIZATION_ID", "FLAGFORGE_TELEMETRY_PROJECT_ID", "FLAGFORGE_TELEMETRY_ENVIRONMENT")) {
        $savedValue = switch ($name) {
            "FLAGFORGE_TELEMETRY_ORGANIZATION_ID" { $originalTelemetryEnvironment.OrganizationId }
            "FLAGFORGE_TELEMETRY_PROJECT_ID" { $originalTelemetryEnvironment.ProjectId }
            "FLAGFORGE_TELEMETRY_ENVIRONMENT" { $originalTelemetryEnvironment.EnvironmentName }
        }
        if ($null -eq $savedValue) {
            Remove-Item "Env:$name" -ErrorAction SilentlyContinue
        } else {
            Set-Item "Env:$name" $savedValue
        }
    }
    if ($demoAppRecreatedForQa) {
        docker compose up -d --no-deps --force-recreate demo-app | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Could not restore the demo app to the existing local environment configuration."
            $restoreFailed = $true
        }
    }
    if ($workerStopped) {
        docker compose up -d --no-deps worker | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Could not restore the worker after the isolated QA run."
            $restoreFailed = $true
        }
    }
    if ($restoreFailed) { throw "Local services could not be fully restored after QA." }
}
