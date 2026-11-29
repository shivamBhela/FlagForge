# Documentation index

This index points to current FlagForge architecture, setup, integration, security and verification guidance. The exact test outcomes and source revision are maintained in one authoritative dated report.

## Understand the system

- [Architecture](ARCHITECTURE.md) — services, data flow, boundaries and storage.
- [Security model](SECURITY.md) — authentication, tenant scoping and protected integrations.
- [Known limitations](KNOWN_LIMITATIONS.md) — implementation boundaries and operational gaps.

## Install and integrate

- [Docker Compose setup](DOCKER_SETUP.md) — Core, Dashboard, Observability and Full profiles.
- [Self-hosted quickstart](SELF_HOSTED_QUICKSTART.md) — local installation and first run.
- [Flagsmith setup](FLAGSMITH_SETUP.md) — Management API, environments and webhooks.
- [Integration guide](INTEGRATIONS.md) — provider, GitHub and OpenTelemetry behavior.

## Verification

- [Verification report](VERIFICATION_REPORT.md) — exact source SHA, test results, skips, failures and environment.
- [Multi-repository scanner report](MULTI_REPO_SCANNING_REPORT.md) — pinned public scan runs, per-repo results and ground-truth notes.

## Developer guides

- [Backend](../backend/README.md)
- [Frontend](../frontend/README.md)
- [Companion CLI](../cli/README.md)
- [Demo application](../demo-app/README.md)
- [Test suites](../tests/README.md)
- [Scanner example](../examples/flagforge-feature-flag-sample/README.md)

For operational details beyond this index, see [Docker Setup](DOCKER_SETUP.md) and [Security](SECURITY.md).