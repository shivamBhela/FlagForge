# End-to-End Test Report

**Run date:** 2026-11-28 (fresh final-hardening-branch rerun)
**Targets:** Current headed Chromium run against the Windows Docker Desktop Compose deployment at `http://localhost:3000`, with the API backed by PostgreSQL.
**Data scope:** The E2E run used a disposable FlagForge QA account, organization, project, environment and synthetic fixtures in the existing local QA database. It did not alter Flagsmith provider data. Existing named Docker volumes were preserved.

**Branch scope:** Results in the current-verification section below were rerun on `fix/flagforge-final-hardening` after the scanner, RBAC, risk evidence and setup changes. Earlier completion-branch and remediation-branch evidence is retained only where labeled historical; it does not replace this run.

**Fresh final-hardening run (2026-11-28):** Backend pytest passed (67 in 53.42s); CLI unittest passed (12 in 0.124s); setup-helper tests passed (3, with one Windows symlink test skipped, 0.16s); frontend lint and TypeScript passed; production build passed (20 routes); npm audit reported 0 vulnerabilities; headed Playwright passed (1 workflow, 14.2s test / 15.9s total). Docker Compose Full profile had 10/10 long-running services healthy, both migration jobs exited 0, and health endpoints passed. Alembic current/head is `010_nullable_rollout_velocity`. The browser used synthetic local fixtures and did not connect or synchronize Flagsmith. Browser console and page errors, HTTP 5xx and unexpected failed requests: none. Screenshots/reports remain ignored local test artifacts.

## Commands and results

| Check | Status | Evidence |
| --- | --- | --- |
| `docker compose config --quiet` | **Passed** | Default configuration and explicit `COMPOSE_PROJECT_NAME=flagforge-clean-qa` both rendered successfully. |
| Compose profile service matrix | **Passed** | Default/Core, Dashboard, Observability and Full service lists rendered; Core omits web, Collector and demo app. Full profile runtime is healthy. |
| `docker compose --profile dashboard --profile observability up --build -d` | **Passed (fresh)** | Full local stack rebuilt; existing named volumes were preserved. |
| `scripts/health-check.ps1` | **Passed** | All 10 long-running services healthy; both one-shot migration containers exited 0; HTTP checks passed for API, web, demo app, Flagsmith liveness and Collector health. |
| Alembic current | **Passed (fresh)** | `010_nullable_rollout_velocity (head)`; migration container exited 0. |
| Backend pytest in project container | **Passed (earlier run)** | 35 passed, one Starlette/httpx deprecation warning. |
| Backend pytest | **Passed (fresh)** | `python -m pytest -q`: 67 passed; includes auth/RBAC/tenant, scanner, risk evidence, telemetry and worker regressions. |
| `npx tsc --noEmit` | **Passed** | Exit code 0. |
| `npm run build` | **Passed** | Next.js 16.4.6 production build generated all 20 app routes. |
| `npm audit` / `npm audit --omit=dev` | **Passed** | Both report zero known vulnerabilities. |
| Headed Playwright Chromium | **Passed (fresh final-hardening branch)** | `PW_HEADLESS=0 npm run test:e2e`: 1 workflow passed in 14.2s (15.9s total) against the rebuilt local Compose app. |
| Clean-checkout installation | **Historical pass** | Earlier commit `acd08d4` was cloned separately and started with distinct Compose-scoped volumes; it was not repeated on this branch. |
| `npm run lint` | **Passed** | All 34 previously recorded findings were fixed; no rule suppression or configuration weakening. |
| Production build resource retry | **Passed after retry** | The first build attempt overlapped with backend tests and Docker health checks and exited with a Node heap out-of-memory error during static page generation. An immediate standalone `npm run build` rerun passed and generated all 20 routes; no heap limit or test configuration was changed. |
| Latest headed Playwright run | **Passed (fresh Compose run, 2026-11-28)** | 1 test passed in 14.2s (15.9s total). Registration/login/logout, form validation, organization/project/environment CRUD, reload persistence, 18 route experiences, synthetic Staging Chaos, search/filter, graph refresh, monitor empty state, Guardian advisory, incidents, cleanup preview, integrations validation and 390px mobile layout passed. No browser console/page errors, HTTP 5xx or unexpected failed requests. Screenshots are in ignored `frontend/test-results/`. |
| Latest Docker status check | **Passed** | Ten long-running services healthy; both one-shot migrations exited 0; Alembic `010_nullable_rollout_velocity (head)`; Full profile health and HTTP checks passed. |
| Docker memory snapshot | **Historical only** | Earlier point-in-time sample measured approximately 0.98 GiB across ten running services against the 3.67 GiB Docker VM limit; this was not repeated and is not a load/soak measurement. |
| Companion CLI unit tests | **Passed (latest; diff responses mocked)** | `python -m unittest discover -s cli/tests -v`: 12 passed, including environment diff classification, duplicate/same-environment rejection, no-input handling and provider error redaction. |
| Setup helper tests | **Passed with skip** | `python -m pytest -q scripts/tests`: 3 passed; one Windows symlink test skipped because symlink creation is unavailable in this environment. |
| Latest frontend lint/type/build | **Passed** | `npm run lint`, `npx tsc --noEmit`, and `npm run build` exited 0; build generated 20 routes (19 static, one dynamic project-detail route). Full and production-only `npm audit` each reported zero vulnerabilities. |
| GitHub Actions CI | **Passed for code/report head** | Draft PR #4 is open against `main`; run [46164560749](https://github.com/shivamBhela/FlagForge/actions/runs/46164560749) completed successfully across all six jobs, including isolated browser E2E, for commit `054dad516977c0c9c45a4440e16d8ffcdf9e6a3a`. This report-only update receives a separate run. |

## Browser workflow

- Verified invalid email validation, then registered a disposable account and created an organization, project and custom environment; verified organization persistence after reload.
- Seeded synthetic demo fixtures in the disposable QA organization and confirmed the response identified them as local synthetic data.
- Opened all 18 existing routes, including the created project detail, and waited beyond loading states. Interacted with scanner search, flag search/filter, synthetic Chaos Lab, dependency-map refresh, Staging monitoring refresh, Guardian advisory output, incident empty states and the cleanup draft preview. Confirmed Integrations shows the disconnected state and the Settings route shows the QA owner's membership.
- Confirmed Chaos Lab stated that it performed no remote flag mutation. The Production lock remained active.
- Checked a 390px mobile viewport for horizontal overflow.
- Logged out and back in; verified organization persistence. Browser console/page errors, HTTP 5xx responses and unexpected failed requests: none.
- The first upgraded-app E2E attempt exposed two harness ordering issues (public auth-route sweep and home-page hydration). The test was corrected and the entire headed suite rerun successfully.
- A final regression assertion verifies that a Critical risk with sufficient histogram data still recommends manual approval while rollback is unavailable. The isolated test passed, then the full backend suite was rerun.
- The route sweep verifies all route content beyond loading; controls listed above were separately exercised. Integrations form validation was tested with an empty token and returned its required-fields message without sending a provider request. Read-only provider-dependent paths were not represented as a live provider test.

Screenshots, traces and test output are in the ignored `frontend/test-results/` and `frontend/playwright-report/` directories. These files contain synthetic QA data only and are not committed.

An earlier Docker-backed registration request remained pending during a Flagsmith/Gunicorn memory failure; the current Compose-backed browser pass verifies registration now completes on the running stack. No unexpected failed network requests occurred. This browser pass does not verify a live provider session; earlier local Flagsmith UI credentials failed once, and no repeated attempts were made.

The fresh isolated checkout at `C:\Users\unbel\Downloads\FlagForge_CleanInstall_QA` also passed the headed Playwright run historically (1 passed, 32.6 seconds). The default project's named volumes were preserved; the fresh checkout created a separate set of volumes. Both installs ran on the same Windows/Docker Desktop host. In this latest run, the same existing stack recovered from a temporary Docker Desktop/WSL stall after an engine restart; no volumes or database contents were reset.

The read-only CLI environment diff has mocked response coverage only; no source/target environment keys were supplied for a live comparison. Current QA did not reconnect to Flagsmith; the earlier local Management API and Staging webhook/sync results below are historical live evidence. A prior isolated restore drill passed for both PostgreSQL databases in temporary tmpfs-backed instances; it was not rerun on this final-hardening branch.

## Real and mocked integrations

- **Flagsmith real local API:** official 2.295.2 instance, pinned by digest. Existing evidence covers project/environment/flag discovery and synchronization, including Staging-only state change detection; Development and Production remained unchanged.
- **Flagsmith live webhook:** provider-signed test callback plus two actual Staging flag updates (enable and restore) were delivered to the private Compose alias, processed, and reconciled. Database evidence shows processed webhook events and completed webhook-triggered sync history. The test flag read back disabled; the temporary provider webhook was removed and the local webhook signing secret cleared. Provider retry behavior and outage recovery were not tested.
- **GitHub:** Branch `fix/flagforge-final-hardening` was initially published at `b9187626818e80a914fec67721b6623ce0cd57e3`; canonical draft PR #4 targets `main`. PRs #1–#3 were cross-linked and closed as superseded without merging; their branches and historical discussion remain. This repository publication does not verify FlagForge's own cleanup-to-PR workflow, which remains mocked/unverified. GitHub Actions run 46164560749 passed all six jobs, including isolated browser E2E, for commit `054dad516977c0c9c45a4440e16d8ffcdf9e6a3a`.
- **Redis worker:** durable Flagsmith sync/repository scan processing and restart recovery were verified previously. `scripts/test-worker-recovery.ps1` additionally verified queued-job completion after restart, graceful SIGTERM, heartbeat removal and healthy restart; no new job types were introduced.
- **OpenTelemetry:** prior end-to-end QA sent demo-app OTLP traffic through the Collector into authenticated, tenant-attributed storage and verified Monitor/Risk outputs. Demo telemetry is not customer traffic.
- **Chaos Lab:** synthetic demonstration only; no load and no provider mutation.
- **Rollback:** disabled with HTTP 501; no provider mutation is represented as successful.

## Remaining limitations

- A second physical machine was not available; clean install evidence covers a separate checkout with isolated volumes on this host only.
- Live GitHub authentication/PR lifecycle and race-safe provider rollback are unverified.
- Provider webhook retries, TLS/public ingress, production restore procedures beyond the isolated drill, HA/load and independent penetration testing are unverified.
- Public hosting is paused by user direction to keep hosting local at ₹0. Render showed no card, zero usage and no pending charges, but included bandwidth/pipeline overages can be billed and no zero-spend cap was verified; no Render resources were created.
- Redis-backed login rate limiting passed unit tests and a live local check against the rebuilt Docker API/Redis (eight 401 responses followed by 429 with `Retry-After`). TypeScript, full lint and production build pass.
