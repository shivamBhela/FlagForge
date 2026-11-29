# FlagForge backend

The backend is the service boundary for FlagForge organizations, provider integrations, source analysis, release-risk evidence and telemetry. It is built with FastAPI and asynchronous SQLAlchemy and runs locally with PostgreSQL and Redis through Docker Compose.

## Service responsibilities

- **API and identity:** JWT-based authentication, organization membership and role-checked routes for projects, environments, repositories, flags and release workflows.
- **Tenant isolation:** organization ownership is checked in API dependencies and database queries. Repository credentials resolve only from the requesting organization's connection for the exact selected repository.
- **Flagsmith:** the API calls the Management API for connection checks, discovery and synchronization. Provider keys are encrypted server-side. Webhook requests validate signatures and replay identifiers before reconciliation.
- **Source scanning:** Python AST and token-aware JavaScript/TypeScript analysis produce file, line, literal-key and dynamic-reference evidence. Public repository archives are size-limited and validated before extraction. Private scans need the selected organization's GitHub connection.
- **Release intelligence:** dependency analysis and the deterministic risk engine produce policy-oriented recommendations from available evidence. Guardian is advisory; rollback returns HTTP 501 without changing a provider.
- **Telemetry:** the authenticated ingestion path validates tenant attribution and persists supported OTLP histogram observations delivered by the Collector.
- **Background jobs:** Redis Streams carry supported repository-scan and Flagsmith-sync jobs with persisted status, retry handling and worker recovery.

## Persistence and migrations

FlagForge stores application records in its PostgreSQL database and evolves the schema through Alembic migrations under alembic/versions. The official Flagsmith stack has a separate PostgreSQL database and separate named volume. Do not point one service at the other database.

The API uses organization identifiers and authorization checks for tenant boundaries; it does not create one PostgreSQL schema per customer. See docs/ARCHITECTURE.md and docs/SECURITY.md for the data and threat models.

## Run locally

The supported integrated setup is the repository's Compose Full profile. For backend-only development, provide PostgreSQL, Redis and the variables from the root .env.example:

    cd backend
    python -m venv .venv
    python -m pip install -r requirements.txt
    alembic upgrade head
    uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

The API health endpoint is /api/v1/healthz and the OpenAPI UI is /api/v1/docs.

## Test

Run from the repository root after installing backend/requirements.txt:

    python -m pytest -q backend/tests

The tests cover authentication, organization membership, RBAC, tenant boundaries, persistence fixtures, scanner parsing and archive security, provider clients and webhooks, risk boundaries, telemetry validation, worker behavior and endpoint contracts. Live Flagsmith, private GitHub access and provider mutation require separate credentials and are not implied by mocked client tests.