# Known Limitations

FlagForge is a local prototype and demonstration project. This page records boundaries that affect how its capabilities should be described.

## Product and integration boundaries

- **Flagsmith connection:** CI uses isolated test services and does not authenticate to a live Flagsmith instance. Earlier local Staging discovery, synchronization and signed-webhook checks are historical evidence, not a fresh result for every branch update.
- **Private repository scanning:** scanner credentials are resolved from the requesting organization's GitHub integration and exact selected repository. Automated tests cover tenant/repository scoping; live private-repository authorization has not been independently verified.
- **Scanner accuracy:** source detection is heuristic and language/parser support is intentionally bounded. There is no broad precision/recall benchmark.
- **Cleanup Studio:** analysis and draft preview are implemented, but FlagForge's own live cleanup-to-GitHub-PR lifecycle remains unverified against external credentials.
- **Telemetry:** runtime views require authenticated OpenTelemetry observations. No data means insufficient evidence; it must not be interpreted as healthy.
- **Chaos Lab:** scenarios are synthetic and do not generate load or mutate Flagsmith state.
- **Rollback:** disabled for safety. The endpoint returns HTTP `501` because race-safe conditional writes have not been established.

## Deployment and operations

- The documented Docker Compose setup is local-development oriented. There is no public hosted instance.
- Public TLS/ingress, multi-node high availability, production load/soak testing and independent penetration testing are not verified.
- Production secret storage/rotation, operational backup/restore procedures and incident response need deployment-specific design and testing.
- Installation evidence is limited to the available Windows/Docker Desktop host; a separate physical-machine verification is not claimed.

## Verification

The [GitHub Actions CI workflow](https://github.com/shivamBhela/FlagForge/actions/workflows/ci.yml) is the source of truth for the latest branch commit. It checks backend/setup tests, CLI tests, frontend lint/type/build/audit, an isolated Docker/Playwright workflow, Compose configuration and repository hygiene. Do not reuse test counts or green status from an older run when evaluating a newer commit.
