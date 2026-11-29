# FlagForge Documentation Index

Welcome to the FlagForge technical and operational documentation. This index organizes all architectural specifications, security models, setup guides, and verification reports.

---

## Architecture & System Design

- **[System Architecture](ARCHITECTURE.md):** Detailed overview of backend services, data models, state machines, and release risk calculation pipelines.
- **[Security Architecture & Review](SECURITY_REVIEW.md):** Threat model, tenant isolation guarantees, SSRF protections, credential encryption at rest, and secret redaction.
- **[Integrations Guide](INTEGRATIONS.md):** Connecting Flagsmith (Cloud & Self-Hosted), GitHub repositories, and OpenTelemetry instrumentation.

---

## Setup, Installation & Deployment

- **[Docker Setup & Compose Profiles](DOCKER_SETUP.md):** Guide to multi-service orchestration across `core`, `dashboard`, `observability`, and `full` profiles.
- **[Self-Hosted Quickstart](SELF_HOSTED_QUICKSTART.md):** Step-by-step local workstation installation and rapid testing.
- **[Flagsmith Configuration Guide](FLAGSMITH_SETUP.md):** Provisioning API tokens, webhook subscriptions, and synchronization keys.

---

## Verification & QA Reports

- **[Master Verification Report](VERIFICATION_REPORT.md):** Comprehensive compilation of test outcomes, test suite metrics, environment details, and execution logs.
- **[Multi-Repository Scanning Report](MULTI_REPO_SCANNING_REPORT.md):** Empirical evaluation of FlagForge AST scanning against multiple external and public repositories.
- **[End-to-End Test Report](END_TO_END_TEST_REPORT.md):** Browser testing records, route inspection logs, and Playwright workflow outputs.
- **[Competition Readiness Report](FINAL_COMPETITION_READINESS_REPORT.md):** Formal audit of competition criteria, implemented capabilities, and operational evidence.
- **[Known Limitations](KNOWN_LIMITATIONS.md):** Complete technical honesty regarding boundary conditions, synthetic modules, and disabled operations (such as HTTP 501 rollback).

---

## Additional References

- **[CLI Reference Manual](../cli/README.md):** Command-line tool commands, usage flags, and local code inspection options.
- **[Backend Architecture & API](../backend/README.md):** Database schemas, migrations, and FastAPI endpoint details.
- **[Frontend Architecture](../frontend/README.md):** Next.js UI structure, state management, and component architecture.
