<div align="center">

# ⚒️ FlagForge

### Feature-flag intelligence for safer releases

**Find where flags are used. Understand their impact. Make better release decisions.**

[![Flagsmith](https://img.shields.io/badge/Built%20around-Flagsmith-16a34a?style=flat-square)](https://github.com/Flagsmith/flagsmith)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)

[Architecture](docs/ARCHITECTURE.md) · [Setup](docs/DOCKER_SETUP.md) · [Security](docs/SECURITY.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md)

</div>

---

## Overview

Feature flags make gradual releases easier, but their code references, dependencies and operational impact can be difficult to track. **FlagForge adds release intelligence around [Flagsmith](https://github.com/Flagsmith/flagsmith)** so teams can inspect flag usage, estimate impact, review runtime signals and make more informed rollout decisions.

Flagsmith remains the feature-flag provider and source of truth. FlagForge does not replace it.

## Capabilities

| Capability | What it does |
|---|---|
| **Code Scanner** | Finds supported feature-flag references in Python, JavaScript and TypeScript repositories. |
| **Dependency Intelligence** | Builds evidence-backed flag-to-component relationships and estimates potential blast radius. |
| **Runtime Monitor** | Displays request, error and latency observations when authenticated telemetry is available. |
| **Release Guardian** | Calculates a deterministic release-risk score and recommends review actions. |
| **Chaos Lab** | Demonstrates synthetic Staging scenarios; it does not generate load or mutate provider state. |
| **Cleanup Studio** | Helps review stale references and prepare human-approved cleanup changes. |
| **Flagsmith Integration** | Imports project, environment, feature and environment-state metadata through the Management API. |
| **Companion CLI** | Provides local scanning and read-only flag/environment helpers. |

## How it works

1. Connect a self-hosted Flagsmith instance with an Organization Management API key.
2. Import flag metadata into FlagForge's tenant-scoped database.
3. Scan source code and record supported flag references with file and line evidence.
4. Build dependency relationships and ingest authenticated OpenTelemetry observations when configured.
5. Review risk and cleanup recommendations before taking any human-approved action.

### Risk scoring

The deterministic score ranges from **0 to 100**:

```text
30% dependency impact + 25% error anomaly + 20% latency anomaly
                 + 15% change criticality + 10% rollout velocity
```

| Score | Level | Recommendation |
|---:|---|---|
| 0–29 | Low | Allow rollout |
| 30–49 | Moderate | Proceed with canary |
| 50–74 | High | Manual approval |
| 75–100 | Critical | Manual approval |

Missing telemetry is insufficient evidence, not healthy telemetry. Scores are advisory and do not guarantee a safe release.

**Rollback is disabled.** The endpoint returns HTTP `501` because safe conditional-write/concurrency guarantees have not been established.

## Architecture

```mermaid
flowchart LR
    Dev[Developer] --> UI[Next.js dashboard]
    UI --> API[FastAPI backend]
    API --> DB[(FlagForge PostgreSQL)]
    API --> Q[(Redis Streams)]
    Worker[Background worker] --> Q
    API <-->|Management API| FS[Self-hosted Flagsmith]
    FS --> FSDB[(Separate Flagsmith PostgreSQL)]
    Demo[Demo app] --> OTEL[OpenTelemetry Collector]
    OTEL -->|Authenticated telemetry| API
```

FlagForge and Flagsmith use separate databases. Integration uses the supported Flagsmith Management API; FlagForge does not access the Flagsmith SQL database directly.

## Technology

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS
- **Backend:** Python 3.11+, FastAPI, Pydantic v2
- **Data:** PostgreSQL 16, async SQLAlchemy, Alembic, Redis 7
- **Provider:** Self-hosted Flagsmith `v2.295.2`
- **Observability:** OpenTelemetry Collector
- **Local runtime:** Docker Compose
- **CLI:** Python companion to the official Flagsmith CLI

## Quick start

**Prerequisites:** Docker Desktop with Linux containers and Docker Compose v2. PowerShell 7 is recommended on Windows.

```powershell
git clone https://github.com/shivamBhela/FlagForge.git
cd FlagForge
.\setup.ps1 -Profile Full
```

The setup script creates a local ignored `.env` with generated secrets when needed, starts the selected services and runs health checks. Existing `.env` values and named data volumes are preserved.

| Profile | Includes |
|---|---|
| `Core` | API, worker, databases, Redis and Flagsmith |
| `Dashboard` | Core plus the web dashboard |
| `Observability` | Core plus OpenTelemetry Collector and demo app |
| `Full` | Core, dashboard and observability |

Useful commands:

```powershell
.\scripts\health-check.ps1 -Profile Full
.\scripts\stop.ps1
```

The stop script preserves data. Do not use `docker compose down -v` unless you intend to delete the project's database and Redis volumes. See [Docker setup](docs/DOCKER_SETUP.md).

## Connect Flagsmith

1. Start the Core or Full profile and complete the initial Flagsmith administrator setup.
2. Create a dedicated demo organization, project, and Development and Staging environments.
3. In Flagsmith, open **Organization Settings → API Access** and create an Organization Management API key.
4. In FlagForge, open **Integrations**, choose the local Flagsmith connection, enter the service API address, test the connection and sync.

An Organization Management API key is different from an environment SDK key and a dashboard password. Keep credentials out of source code and browser-visible variables. See the [Flagsmith setup guide](docs/FLAGSMITH_SETUP.md).

## Companion CLI

The CLI delegates supported provider commands to the official Flagsmith CLI and adds local source scanning. It is **not** an official Flagsmith plugin or fork. Sync is dry-run only and environment comparison is read-only. See [CLI documentation](cli/README.md).

## Verification

The [GitHub Actions workflow](https://github.com/shivamBhela/FlagForge/actions/workflows/ci.yml) runs backend and setup tests, CLI tests, frontend lint/type/build and dependency audit, Docker Compose validation, repository-hygiene checks, and an isolated Docker/Playwright browser workflow.

Use the latest successful workflow run as the source of truth for the exact branch commit and test counts. Historical local QA reports have been removed from the submission tree to avoid presenting stale results as current.

## Status and limitations

FlagForge is a **local prototype and demonstration project, not production-ready software**.

- A fresh Flagsmith authentication/synchronization round trip is not part of every CI run; earlier isolated Staging sync and webhook checks are historical evidence.
- Cleanup Studio's own live GitHub PR lifecycle is not verified end-to-end against external credentials.
- Chaos Lab uses synthetic scenarios only; it does not generate load or change Flagsmith state.
- Runtime monitoring requires real authenticated telemetry. Missing data must not be interpreted as healthy.
- Rollback remains disabled (HTTP 501).
- Public hosting, TLS, high availability, production load testing and independent security testing are not verified.

Read [Known limitations](docs/KNOWN_LIMITATIONS.md) and the [security review](docs/SECURITY_REVIEW.md) before using the project beyond a local demo.

## Repository layout

```text
backend/       FastAPI application, services, models, migrations and tests
frontend/      Next.js dashboard and Playwright browser tests
demo-app/      Reference feature-flag and telemetry app
cli/           Companion CLI and tests
docs/          Architecture, setup, security and limitation notes
scripts/       Local setup, health-check, stop and recovery helpers
docker-compose.yml
setup.ps1 / setup.sh
```

## Documentation

[Architecture](docs/ARCHITECTURE.md) · [Docker setup](docs/DOCKER_SETUP.md) · [Self-hosted quickstart](docs/SELF_HOSTED_QUICKSTART.md) · [Flagsmith setup](docs/FLAGSMITH_SETUP.md) · [Integrations](docs/INTEGRATIONS.md) · [Security review](docs/SECURITY_REVIEW.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md) · [CLI guide](cli/README.md)

---

<div align="center"><sub>Built for safer, more informed feature-flag releases.</sub></div>
