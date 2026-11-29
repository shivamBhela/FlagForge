# FlagForge demo application

The demo app is a small local HTTP service for producing repeatable example request and telemetry data. It helps demonstrate how request-level observations can flow through the OpenTelemetry Collector into FlagForge.

## What it demonstrates

- GET /checkout returns a stable response shape with a hash-based canary assignment for a supplied user ID.
- GET /checkout?fail=true returns a controlled 500 response for QA.
- Non-health requests emit an OTLP/HTTP request-duration histogram with route, response code, organization, project, environment and example flag-key attributes when organization and project IDs are configured.
- The Collector can forward authenticated telemetry to the FlagForge ingestion endpoint.

The example currently does not call Flagsmith to evaluate a real flag. The response labels the illustrative flag name but uses a deterministic hash to divide users between response variants. It generates synthetic demonstration traffic, not customer traffic.

## Run with the local Compose stack

Start the Full profile from the repository root:

    .\setup.ps1 -Profile Full

The service is available at http://localhost:8080. Check health and request a normal or controlled-error example:

    curl http://localhost:8080/healthz
    curl "http://localhost:8080/checkout?user_id=qa-user"
    curl "http://localhost:8080/checkout?user_id=qa-user&fail=true"

Telemetry export is skipped unless FLAGFORGE_TELEMETRY_ORGANIZATION_ID and FLAGFORGE_TELEMETRY_PROJECT_ID are configured in ignored .env. The Collector must be running and OTEL_INGEST_TOKEN must match the FlagForge API configuration.

## Launch by itself

    cd demo-app
    python -m pip install -r requirements.txt
    uvicorn main:app --host 127.0.0.1 --port 8080

For standalone use, set OTEL_EXPORTER_OTLP_ENDPOINT only if a compatible Collector is reachable. Without tenant IDs the app serves HTTP requests but emits no FlagForge-attributed metric.