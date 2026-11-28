# Known Limitations

This report separates live local verification from mocked, synthetic and unavailable integrations. See the [final readiness report](FINAL_COMPETITION_READINESS_REPORT.md) for current evidence.

## High

- **Production deployment hardening is incomplete.** This Compose stack is local-development oriented. Public TLS/ingress, production recovery procedures beyond the isolated restore drill, high availability, key rotation/expiry procedures and an independent security review have not been verified. Do not expose this stack publicly.
- **FlagForge's application PR workflow is unverified.** Repository branch/PR publication does not prove the application's own cleanup-to-PR workflow, which remains mock-tested only. The final-hardening branch is published and canonical draft PR #4 is open against `main`; GitHub Actions run 46164560749 passed all six jobs, including isolated browser E2E, for report head `054dad516977c0c9c45a4440e16d8ffcdf9e6a3a`.

## Medium

- **Remote rollback is disabled for safety.** The pinned Flagsmith API accepts environment-scoped feature-state writes, but this deployment has not established a conditional-write/concurrency guarantee that would let FlagForge promise race-safe restoration after an incident. The Guardian endpoint returns HTTP 501 without mutating the provider. Risk evaluation remains advisory.
- **Worker job coverage is limited.** Redis Streams handlers cover Flagsmith sync and repository scans. Dependency graph generation, telemetry aggregation, risk evaluation and cleanup analysis remain synchronous local operations.
- **Login rate limiting is implemented and locally verified.** It depends on Redis, fails closed when Redis is unavailable, and has not had an independent security review or external load test.
- **Chaos Lab is synthetic.** It changes no provider state and sends no load. Its UI identifies the scenario as simulated and confines the scenario label to Staging.
- **Installation testing is same-host only.** A fresh isolated checkout with separate Compose volumes passed the documented setup, migrations, health checks and browser workflow on this Windows/Docker Desktop host. A second physical machine was not available.
- **Flagsmith retry semantics are not fully verified.** A real provider test event and real Staging flag changes were delivered and processed. Provider retry/backoff behavior under callback outage and duplicate provider retry delivery were not tested.
- **Flagsmith is disconnected in the latest local QA session.** The Integrations page showed no connected instance; this pass performed only empty-form validation, without sending a provider request. Earlier isolated Staging synchronization and signed webhook tests are historical and were not repeated. A new live round trip needs a valid Organization Management API token entered locally; no credential should be sent in chat.
- **Public hosting is paused by user direction to keep the budget at ₹0.** There is no public URL. Render's included bandwidth and pipeline limits can incur charges when exceeded, and a $0 spending cap was not verified; no Render resources were created.
- **Provider-specific rollback is unverified and disabled; FlagForge's own external GitHub cleanup/PR lifecycle is unverified.**

## Low

- The backend suite emits a Starlette/httpx test-client deprecation warning.
- Compose defaults use nonstandard local PostgreSQL and Redis host ports to avoid common service collisions; the setup script now checks configured host ports.
- Browser QA and scanner/chaos/cleanup examples use synthetic QA records where identified. They are not customer or production data.

## Explicitly unverified

- Live use of FlagForge's PR workflow, separate from the already verified repository publication and draft PR.
- Provider conditional-write semantics for rollback under concurrent changes.
- Flagsmith webhook delivery retries and outage recovery behavior.
- Public TLS, production recovery procedures beyond the isolated drill, multi-node deployment, production load and independent penetration testing.

## Latest local verification note (2026-11-28, `fix/flagforge-final-hardening`)

The fresh final-hardening run passed backend pytest (67 in 53.42s), CLI unittest (12), setup-helper tests (3 passed, 1 Windows symlink test skipped), frontend lint and TypeScript, production build (20 routes), npm audit (0 vulnerabilities), Docker Compose validation, and headed Chromium Playwright (1 passed in 14.2s; 15.9s total). Full Compose health reported 10/10 long-running services healthy; both migration jobs exited 0; Alembic current/head is `010_nullable_rollout_velocity`. Browser console/page errors, HTTP 5xx and unexpected failed requests were absent. The browser Monitor was empty. Chaos output is synthetic and is not provider mutation or customer telemetry. Earlier local Staging Flagsmith sync/webhook and isolated backup/restore checks are historical, not rerun in this pass. Playwright artifacts are local and ignored by Git.
