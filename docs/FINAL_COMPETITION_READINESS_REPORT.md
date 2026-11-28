# Competition Verification and Limitations

**Project:** FlagForge  
**Repository:** [shivamBhela/FlagForge](https://github.com/shivamBhela/FlagForge)  
**Verification source:** [GitHub Actions CI workflow](https://github.com/shivamBhela/FlagForge/actions/workflows/ci.yml)

## Project status

FlagForge is a local prototype built around self-hosted Flagsmith. It is suitable for a controlled demonstration, but it is **not production-ready**. No public deployment is part of this submission.

## Automated verification

The repository CI workflow runs six checks:

| Check | What it verifies |
|---|---|
| Backend and setup tests | Python backend regression suite and setup-helper tests |
| CLI tests | Companion CLI unit tests |
| Frontend checks | ESLint, TypeScript, production build and npm audit |
| Browser workflow | Isolated Docker Compose stack and Playwright browser workflow |
| Docker Compose configuration | Compose configuration parses successfully |
| Repository hygiene | No tracked `.env`, generated DB/TypeScript artifacts or merge-conflict markers; patch whitespace check |

The workflow runs for pull requests targeting `main`, relevant hardening branches and manual dispatches. **Use the latest successful Actions run to verify the exact commit submitted.** A green run on an older commit is not evidence for a newer branch head.

## Functional boundaries

- **Flagsmith:** CI does not authenticate to a live Flagsmith instance. Earlier isolated local Staging discovery/synchronization and signed webhook checks are historical evidence and must not be described as freshly tested by CI.
- **Repository scanning:** automated regression tests cover supported scanner patterns, archive constraints and tenant-scoped GitHub credential resolution. Scanner results remain heuristic; broad precision/recall and live private-repository authorization are not independently benchmarked.
- **GitHub cleanup workflow:** UI/backend contract and mocked tests exist, but FlagForge's own cleanup-to-PR lifecycle has not been verified end-to-end with live external credentials.
- **Telemetry:** the application accepts authenticated OpenTelemetry data. Missing telemetry is insufficient evidence, not a healthy signal; demo traffic is not customer traffic.
- **Chaos Lab:** scenarios are synthetic demonstrations only. They do not generate load or mutate Flagsmith.
- **Rollback:** deliberately disabled; the endpoint returns HTTP `501` without changing provider state.

## Before any shared or production deployment

A real deployment would require, at minimum, trusted TLS ingress, reviewed network exposure, managed secret storage and rotation, tested backup/restore procedures, production rate-limit/CORS/database policies, high-availability and load testing, and an independent security assessment.

See [Security review](SECURITY_REVIEW.md), [Known limitations](KNOWN_LIMITATIONS.md) and [Architecture](ARCHITECTURE.md) for implementation details.
