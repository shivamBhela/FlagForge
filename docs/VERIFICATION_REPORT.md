# FlagForge Verification Report

**Run date:** 2026-11-29\
**Application code and browser-test commit:** `845285f1d77d196d49f4b26af0792012fe256c2d`\
**Branch:** `fix/flagforge-final-hardening`\
**Environment:** Windows 11 Home Single Language; Python 3.11.9; Node.js 24.13.0; npm 11.6.2; Docker Engine 29.9.3; Docker Compose 5.7.0; Playwright 1.65.1.\
**Scope:** Local Docker deployment, automated backend/CLI/frontend checks, headed Chromium E2E, operational QA scripts, and pinned public-repository scanner observations. This report is evidence for this local run, not a production-readiness certification.

## Result summary

| Area | Result | Evidence |
| --- | --- | --- |
| Backend | **Passed** | Backend virtual-environment pytest: 72 passed; one Starlette/httpx deprecation warning. |
| CLI | **Passed** | `python -m unittest discover -s cli/tests -v`: 15 passed. |
| Setup scripts | **Passed with skip** | `python -m pytest -q scripts/tests`: 3 passed, 1 skipped (Windows symlink privilege limitation). |
| Frontend lint | **Passed** | `npm run lint`: exit 0. |
| Frontend TypeScript | **Passed** | `npx tsc --noEmit`: exit 0. |
| Production build | **Passed** | `npm run build`: exit 0; Next.js generated 20 route entries. |
| Dependency audit | **Passed** | `npm audit --audit-level=low`: 0 vulnerabilities reported. |
| Browser E2E | **Passed** | Headed Playwright/Chromium: 1 test passed; test 51.7 s, suite 54.4 s; 17 user-facing route views and desktop/mobile integration screenshots. |
| Docker Compose | **Passed** | Full profile config validation succeeded; 10 long-running services healthy; both migration jobs exited 0. |
| Database | **Passed** | `alembic current`: `010_nullable_rollout_velocity (head)`. |
| Worker recovery | **Passed** | Recovery script: queued `PENDING` job completed after restart, one attempt, graceful stop and heartbeat cleanup verified. |
| OTLP and risk flow | **Passed with synthetic data** | Isolated local demo-app telemetry reached Collector, API, and database; 76 requests, 75 successful, 1 intentional demo error; Risk Engine returned `SUFFICIENT` confidence / `HIGH` band / score 50.35. |
| Multi-repository scan | **Observed; not an accuracy benchmark** | Five public upstream repositories scanned at pinned commit SHAs plus a two-file local sample. Details in [the scanner report](MULTI_REPO_SCANNING_REPORT.md). |
| Live Flagsmith integration | **Not tested** | No fresh QA credentials were available. Local Flagsmith containers being healthy does not prove FlagForge connected or synchronized with them. |
| Public hosting | **Not achieved** | This verification covers the local deployment only; no public URL is claimed. |

## Commands and coverage

### Backend

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

**Result:** 72 passed in 49.54 seconds; one Starlette/httpx deprecation warning. The tests cover authentication and JWT behavior, organization membership and tenant isolation, role authorization, database CRUD, credential encryption and SSRF controls, provider client behavior, signed webhook validation and deduplication, repository scanning, dependency graph behavior, Chaos Lab policy boundaries, telemetry ingestion, risk calculations, and release/cleanup services through unit and API tests. Provider-facing tests that use mocked responses are not live provider evidence.

Risk-band boundary tests cover 0–29.99 (`LOW`), 30–49.99 (`MODERATE`), 50–74.99 (`HIGH`), and 75–100 (`CRITICAL`). Automated provider rollback remains intentionally unimplemented and returns HTTP 501.

An exploratory run with the global Python interpreter passed 69 tests but failed three async tests because that interpreter did not have the project's `pytest-asyncio` dependency. The supported backend virtual environment was then used and the complete suite passed. This was an environment-selection failure, not a passing result hidden by weakening tests.

### CLI and setup scripts

```powershell
python -m unittest discover -s cli/tests -v
python -m pytest -q scripts/tests
```

**Results:** CLI 15 passed. Setup/script tests 3 passed, 1 skipped because non-privileged Windows did not permit the POSIX-style symlink fixture. The CLI tests include pinned repository refs, invalid ref rejection, scan safety, archive traversal protection, comment handling, and read-only environment comparison output masking. Environment-comparison tests use mocked provider responses; no live environment comparison was run.

### Frontend

```powershell
npm run lint
npx tsc --noEmit
npm run build
npm audit --audit-level=low
npm run test:e2e
```

All five commands passed. The production build generated 20 route entries. Headed Playwright ran against local Chromium and visited 17 user-facing route views, clicking the sidebar navigation for navigation routes. The workflow covered account registration/login/logout, organization/project/environment creation, reload persistence, synthetic demo seeding, Staging-only Chaos Lab, search and scanner interactions, dependency graph, telemetry empty state, Release Guardian, incidents, Cleanup Studio, integration validation, responsive 390px layout, authentication persistence, and navigation. The test asserted no JavaScript/console errors, failed requests, or HTTP 5xx responses in the FlagForge workflow. The demo-app test deliberately exercises one HTTP 500 error case; its single error was included in the synthetic OTLP sample and is not represented as an application outage.

Screenshots are available locally under `frontend/test-results/` (17 route captures plus `integrations-desktop.png` and `integrations-mobile-390.png`). Playwright output under `frontend/playwright-report/` is generated test evidence and is ignored by Git; it is not included in the commit. Screenshots were visually inspected at desktop and 390px widths; no horizontal overflow was observed in the inspected screens.

### Docker, database, workers, and telemetry

```powershell
docker compose --profile dashboard --profile observability config --quiet
scripts/health-check.ps1 -Profile Full
docker compose exec -T api alembic current
scripts/test-worker-recovery.ps1
scripts/qa-worker-otel.ps1
```

Compose configuration validation passed. The Full profile has 10 healthy long-running services: API, worker, PostgreSQL, Redis, Flagsmith PostgreSQL, Flagsmith API, Flagsmith task processor, web frontend, OpenTelemetry Collector, and demo app. The FlagForge migration and Flagsmith database migration jobs both exited successfully. The live database reported `010_nullable_rollout_velocity (head)`.

Worker restart recovery completed with `queued_status=PENDING`, `recovered_status=COMPLETED`, `attempts=1`, verified graceful stop, heartbeat removal, and healthy restart. The telemetry test used an isolated QA organization/project and synthetic demo-app requests, not real user or production telemetry. It recorded 76 requests (75 successful, 1 expected demo error), p95 5 ms, error rate 0.0132, and a Risk Engine result with sufficient confidence. No provider feature flag was mutated. Test data remains in the local database; existing Docker volumes were preserved.

The first attempts of the worker/telemetry QA helper exposed test-fixture issues (an invalid example repository URL, a request field rejected by the API, and an immediate read-before-write propagation race). The helper was corrected to use a valid public repository URL, omit the unsupported field, and retry the read for up to 30 seconds. The final repeated runs passed. These failures are recorded as QA harness defects and are not counted as product passes.

The sampled API/worker/web startup logs contained no errors or exceptions. The OTel Collector emitted startup warnings about in-container listeners bound to `0.0.0.0`; published host ports remain bound to loopback. The demo app emitted the single intentional QA 500 described above.

## Security and data boundaries

- A pattern scan across 227 tracked files found no matches for the checked common GitHub/API token, credential, or private-key patterns. This is a limited pattern scan, not a comprehensive secret audit.
- `.env`, the backend local database, Playwright screenshots, and Playwright report output are ignored by Git. They were not staged.
- No credentials or provider keys were printed, added to documentation, or committed. An inherited GitHub token was rejected during an initial public archive request; scans were repeated anonymously. No token value was exposed.
- Organization and project records used for operational checks are isolated QA data. Existing named Docker volumes and databases were retained.
- Chaos Lab was run against synthetic Staging data only; it did not modify a provider flag or target production.
- OTLP metrics are generated test traffic, not real customer telemetry. An empty Monitor state is not evidence of operational health.
- The scanner inspected public source archives at pinned revisions; it did not execute those repositories. It is not evidence of a connected Flagsmith instance.
- TLS ingress, public exposure, independent penetration testing, high availability, load capacity, disaster recovery, and production account recovery were not tested.

## External integration status

The local self-hosted Flagsmith services are running and healthy, but there was no authorized fresh Flagsmith credential available for a live FlagForge connection. Therefore project/environment discovery, real synchronization, live flag-change detection, and live webhook delivery are **not verified**. Backend tests validate mocked provider behavior and webhook signing logic only. Previously exposed credentials were not reused. No production flags were changed.

## Test artifacts and source history

The application code, test, and QA-helper fixes verified above are at `845285f1d77d196d49f4b26af0792012fe256c2d`. This report and the scanner report are documentation updates made after those checks; they do not alter application behavior. Local screenshots and reports are generated artifacts and remain untracked/ignored. See the [scanner evaluation](MULTI_REPO_SCANNING_REPORT.md) for pinned upstream revisions and per-repository observations.
