# Security Review

**Scope:** Static review of the local FlagForge repository and Docker Compose deployment, backend implementation and automated regression coverage. This is not a penetration test or independent security audit.

The [GitHub Actions CI workflow](https://github.com/shivamBhela/FlagForge/actions/workflows/ci.yml) runs authentication, authorization, tenant-isolation, scanner, risk-evidence, telemetry, worker, frontend and dependency checks. Consult the latest run for the exact commit and current results. Automated checks do not prove that the application is secure against an independent attacker.

## Security controls and boundaries

- **Local ingress:** published Compose ports bind to `127.0.0.1`. Docker-internal traffic uses the Compose network. This reduces accidental LAN exposure but does not provide TLS or protect against other local users/processes.
- **GitHub credentials:** fine-grained tokens are encrypted at rest. Credentials are resolved through the requesting organization's GitHub connection and exact selected repository; the scanner does not use a process-wide `GITHUB_TOKEN`. Credentials are not returned in browser responses.
- **Flagsmith URLs and webhooks:** outbound URL validation rejects loopback, link-local, reserved, metadata and unallowlisted private addresses. Webhook signatures use raw-body HMAC verification, replay protection and tenant-scoped processing. Signing secrets are encrypted at rest.
- **Authentication and tenancy:** JWT/password authentication, organization membership, role enforcement, owner/admin constraints, last-owner protection and cross-tenant isolation have automated regression coverage.
- **Repository scanner:** source archive size, expanded size, archive paths and supported input types are constrained. Symlinks and unsupported/binary inputs are rejected; repository contents are not executed. Scanner output remains heuristic.
- **Risk and release actions:** missing rollout/telemetry inputs remain missing evidence. Risk advice is non-authoritative. Remote rollback is disabled and returns HTTP `501` without provider mutation.
- **Login throttling:** `/auth/login` uses Redis-backed atomic counters with HMAC-hashed identifiers, returns HTTP `429` with `Retry-After` when limits are reached, and fails closed with HTTP `503` if Redis is unavailable.
- **Frontend dependencies:** the CI workflow runs npm audit. Review the latest run for current dependency-audit results.
- **Secrets and artifacts:** local `.env` files, databases, build output and browser artifacts are gitignored. Never commit credentials or paste provider secrets into issues, logs or chat.

## Remaining work before a shared or production deployment

1. Terminate TLS at a trusted ingress and restrict access to intended users/networks.
2. Store secrets in an appropriate secret manager and define tested key/token rotation procedures.
3. Back up both PostgreSQL databases and Redis persistence as required; perform restore drills.
4. Review production CORS, rate-limit thresholds, database roles, Redis authentication/network policy, monitoring and incident response.
5. Run an independent threat model and penetration test against the intended deployment.

The current local stack remains a development/demo deployment and is not production-ready.
