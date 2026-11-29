# FlagForge

## Feature-flag intelligence for safer releases

FlagForge adds source, dependency, runtime and policy context around feature flags managed by [Flagsmith](https://github.com/Flagsmith/flagsmith). It helps engineers answer a practical question before rollout: **what code depends on this flag, what signals are available, and what review does the current evidence support?**

Flagsmith remains the system of record for flag configuration and evaluation. FlagForge provides an organization-scoped workspace for release intelligence; it does not replace the provider.

### Who it helps

- **Developers** locating flag calls, checking environment differences and reviewing cleanup candidates.
- **Release engineers** understanding dependencies and seeing deterministic, policy-based risk guidance.
- **Platform teams** connecting provider data and authenticated OpenTelemetry metrics to a shared release workflow.

## What teams can do

| Area | Developer benefit |
| --- | --- |
| Flagsmith integration | Import project, environment and flag metadata into a tenant-scoped workspace. |
| Source scanner | Find supported Python, JavaScript and TypeScript flag references with file and line evidence; dynamic keys are reported without guessing. |
| Dependency map | Trace source-backed flag-to-file relationships and review potential blast radius. |
| Release Guardian | Calculate a deterministic 0–100 risk score from policy weights, dependency evidence and available telemetry. |
| Runtime monitor | Inspect authenticated request, error and latency metrics when an organization has configured a telemetry source. |
| Incidents and audit history | Review recorded events and release context in the workspace. |
| Cleanup Studio | Inspect candidate references and preview a human-reviewed change. |
| Chaos Lab | Explore clearly labeled synthetic Staging scenarios without provider mutation or generated load. |
| Companion CLI | Run local or public-repository scans and read-only environment comparisons from a terminal. |
| Organization security | Keep projects, integrations, credentials and data scoped to organization membership and role checks. |

Guardian recommendations are advisory. Missing telemetry is insufficient evidence, not a healthy signal. Automated provider rollback is unavailable: its endpoint returns HTTP 501 and does not mutate Flagsmith. FlagForge's application-owned GitHub cleanup-to-PR workflow has not been live-verified; see the dated verification report.

## How it works

1. An organization connects its Flagsmith instance through the Management API.
2. FlagForge stores provider credentials encrypted on the backend and imports provider metadata.
3. Developers scan local source or an authorized GitHub repository. Scans extract supported calls and line-level evidence; repository code is never executed.
4. Evidence-based dependency relationships and configured telemetry become inputs to policy evaluation.
5. Engineers review risk, incident context and cleanup previews before making changes in Flagsmith or source control.

The local demo also includes synthetic sample records; those are labeled separately from live provider and customer telemetry.

## Architecture

    Next.js dashboard ── REST/JWT ── FastAPI API ── PostgreSQL
                                         │
                                         ├── Redis Streams ── background worker
                                         ├── Flagsmith Management API
                                         └── authenticated OTLP ingestion ← Collector ← demo app
    Companion CLI ── local source scan / read-only public GitHub archive scan

FlagForge and the self-hosted Flagsmith service use separate PostgreSQL databases. Redis supports queued repository scans and synchronization. The scanner runs repository download, extraction and parsing off the API event loop. See [Architecture](docs/ARCHITECTURE.md) for the detailed service and data flows.

## Run the local demonstration

### Requirements

- Docker Desktop or Docker Engine with Compose v2
- Python 3.11+ for environment setup and CLI use
- Node.js 20+ for frontend development and browser tests

From a fresh clone, generate local configuration and start the full local stack:

    git clone https://github.com/shivamBhela/FlagForge.git
    cd FlagForge
    python scripts/ensure_env.py
    .\setup.ps1 -Profile Full

On Linux or macOS, use:

    python3 scripts/ensure_env.py
    ./setup.sh Full

The setup scripts preserve existing named volumes and create a gitignored .env when needed. To start only the API, databases, worker and Flagsmith services, use the Core profile instead of Full.

When the Full profile is healthy, open:

- Dashboard: http://localhost:3000
- API documentation: http://localhost:8000/api/v1/docs
- Flagsmith: http://localhost:8081
- Demo app health: http://localhost:8080/healthz

Register a dedicated QA user in the dashboard. Configure real provider credentials only in the local Integrations screen or ignored .env; never commit tokens. Host ports bind to loopback by default.

## Scan source with the CLI

Install the companion package from the repository root:

    python -m pip install -e ./cli
    flagforge --help
    flagforge scan examples/flagforge-feature-flag-sample
    flagforge scan-repo https://github.com/Flagsmith/flagsmith-js-client
    flagforge scan-repo https://github.com/Flagsmith/flagsmith-js-client --ref main
    flagforge dependencies

The CLI reads source files and public GitHub archives without executing repository code. Provider commands delegate to the official Flagsmith CLI. Environment comparison is read-only; CLI synchronization is dry-run only.

## Verify changes

Run these checks from the repository root:

Activate a Python environment with backend/requirements.txt installed before running the Python test commands.

    cd backend
    python -m pytest -q

    cd ../
    python -m unittest discover -s cli/tests -v
    python -m pytest -q scripts/tests

    cd frontend
    npm ci
    npm run lint
    npx tsc --noEmit
    npm run build
    npm run test:e2e

The browser workflow needs the local application and database services running. The [Verification Report](docs/VERIFICATION_REPORT.md) records fresh results, skipped checks, benchmark evidence and integration boundaries for a specific source revision. GitHub Actions provides the corresponding backend, CLI, frontend, Compose, hygiene and isolated-browser jobs.

## Documentation

- [System architecture](docs/ARCHITECTURE.md)
- [Local Docker setup](docs/DOCKER_SETUP.md) and [self-hosted quickstart](docs/SELF_HOSTED_QUICKSTART.md)
- [Flagsmith setup](docs/FLAGSMITH_SETUP.md) and [integrations](docs/INTEGRATIONS.md)
- [Security review](docs/SECURITY.md) and [known limitations](docs/KNOWN_LIMITATIONS.md)
- [Verification report](docs/VERIFICATION_REPORT.md) and [multi-repository scan results](docs/MULTI_REPO_SCANNING_REPORT.md)
- [Backend](backend/README.md), [frontend](frontend/README.md), [CLI](cli/README.md), [demo app](demo-app/README.md), [tests](tests/README.md) and [example project](examples/flagforge-feature-flag-sample/README.md)

## License

FlagForge is available under the [Apache License 2.0](LICENSE).
