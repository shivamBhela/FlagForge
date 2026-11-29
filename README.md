#                                    ⚒️ FlagForge

<div align="center">

## Understand Every Flag. See the Impact. Release with Confidence.

**An intelligent feature-flag analysis and release-safety platform built around Flagsmith.**

Discover hidden dependencies. Visualize potential impact. Evaluate release risks. Make informed engineering decisions.

<br/>

[![CI](https://github.com/shivamBhela/FlagForge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/shivamBhela/FlagForge/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-black?logo=next.js)
![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

[Explore Repository](https://github.com/shivamBhela/FlagForge) · [Architecture](docs/ARCHITECTURE.md) · [Verification](docs/VERIFICATION_REPORT.md) · [Documentation](docs/README.md)

</div>

---

# 🚀 Why FlagForge?

Feature flags make modern software releases flexible. Teams can introduce functionality gradually, control feature availability and manage different environments without repeatedly deploying application code.

But as applications grow, feature flags become harder to manage.

A single flag might be referenced across multiple files, components and services. Changing or removing it without understanding those relationships can introduce unexpected behaviour.

Developers need answers to important questions:

- Where is this feature flag used?
- Which components and services depend on it?
- What is the potential impact of changing it?
- Are runtime signals available to support a release decision?
- Which feature references may be ready for cleanup?
- How can teams evaluate release risk before making changes?

**FlagForge brings these questions into one unified engineering workspace.**

It adds code intelligence, dependency visibility, runtime observations and policy-driven release assessment around Flagsmith.

Flagsmith remains the source of truth for feature-flag configuration and evaluation. FlagForge extends the development and release workflow rather than replacing the provider.

# ✨ What Makes FlagForge Powerful?

| Capability | What it delivers | Developer benefit |
|---|---|---|
| 🔎 **Code Scanner** | Detects supported feature-flag references in Python, JavaScript and TypeScript. | Locate flag usage with file, line and source evidence. |
| 🕸️ **Dependency Intelligence** | Maps inferred relationships between flags, files, components and services. | Understand potential blast radius before changing a flag. |
| 🛡️ **Release Guardian** | Calculates deterministic release-risk scores using configurable policy weights. | Make more informed release and approval decisions. |
| 📡 **Live Monitor** | Displays authenticated OpenTelemetry request, error and latency observations. | Understand available runtime evidence around feature releases. |
| 🧪 **Chaos Lab** | Provides controlled synthetic failure scenarios and comparisons. | Explore possible failure behaviour without changing provider state. |
| 🚨 **Incidents & Audit Trail** | Records incident and release-related activity. | Maintain visibility into recorded operational events. |
| 🧹 **Cleanup Studio** | Identifies candidate stale references and supports cleanup review. | Help reduce feature-flag technical debt. |
| 🔗 **Flagsmith Integration** | Imports project, environment, feature and environment-state metadata. | Connect release intelligence to the existing flag-management workflow. |
| 💻 **Companion CLI** | Supports source scanning, repository inspection and read-only environment comparisons. | Bring FlagForge analysis into developer workflows. |
| 🔐 **Organization Security** | Applies organization-scoped access, role checks and protected credential handling. | Keep project and integration data separated by organization. |

# 🧠 Explore the FlagForge Platform

## 1. Mission Control — A Unified Overview

Get a central view of projects, feature-flag information, release activity and available operational evidence.

Mission Control provides an entry point into the different parts of the FlagForge workflow.

## 2. Code Intelligence — Discover Feature Flags

The Code Scanner analyzes supported source-code patterns and identifies feature-flag references.

It provides:

- Flag names and source evidence.
- File and line references.
- Python AST-based scanning.
- JavaScript and TypeScript reference detection.
- Dynamic-reference identification without guessing unknown keys.
- Local repository and public GitHub archive scanning.

Repository archives are inspected as source data. Their code is not executed by the scanner.

## 3. Dependency Map — Visualize the Impact

Understanding a flag's name is not enough. Developers also need to understand where it is connected.

Dependency Intelligence builds a visual representation of inferred relationships between flags, files, components and services.

This helps teams investigate potential blast radius and identify dependencies that deserve attention before a release or cleanup operation.

## 4. Release Guardian — Make Evidence-Based Decisions

Release Guardian is FlagForge's deterministic risk-assessment engine.

It evaluates five weighted factors:

| Risk factor | Weight |
|---|---:|
| Dependency Impact | 30% |
| Error Anomaly | 25% |
| Latency Anomaly | 20% |
| Change Criticality | 15% |
| Rollout Velocity | 10% |

The resulting score ranges from 0 to 100.

| Risk score | Classification | Suggested action |
|---:|---|---|
| 0–29 | 🟢 Low | Allow rollout |
| 30–49 | 🟡 Moderate | Proceed with canary |
| 50–74 | 🟠 High | Manual approval |
| 75–100 | 🔴 Critical | Manual approval |

The engine uses available dependency and runtime evidence to guide decisions. Missing telemetry is treated as insufficient evidence rather than proof of healthy operation.

Risk scores are advisory and are not guarantees of release safety.

## 5. Chaos Lab — Explore Failure Scenarios

Chaos Lab provides synthetic Staging scenarios for exploring how changes in error rates and response latency can affect release-risk evaluation.

Developers can compare:

- Baseline conditions.
- Synthetic failure conditions.
- Error-rate differences.
- Response-latency differences.
- Resulting risk assessments.

This is a controlled demonstration environment. It does not generate real application load or mutate Flagsmith state.

## 6. Runtime Intelligence — Observe Application Signals

Through OpenTelemetry integration, FlagForge can ingest authenticated runtime observations.

The Runtime Monitor provides visibility into:

- Request counts.
- Error rates.
- Response latency.
- Telemetry windows.
- Feature-flag attribution.

When telemetry is unavailable, FlagForge explicitly identifies the lack of evidence rather than reporting a misleading healthy state.

## 7. Cleanup Studio — Manage Feature-Flag Technical Debt

Over time, unused feature flags and outdated references can accumulate.

Cleanup Studio helps developers identify candidate references, inspect source evidence and prepare changes for human review.

The objective is to make feature-flag cleanup more understandable and controlled.

---

# 🏗️ Architecture & Technology

FlagForge uses a multi-service architecture designed around a clear separation between the provider, analysis platform, background processing and application interface.

## System Architecture

```mermaid
flowchart TB
    DEV[Developer / Release Engineer]

    subgraph FLAGFORGE[FlagForge Platform]
        UI[Next.js Dashboard]
        API[FastAPI Backend]
        DB[(FlagForge PostgreSQL)]
        REDIS[(Redis Streams)]
        WORKER[Background Worker]
        CLI[Companion CLI]
        RISK[Release Guardian]
        GRAPH[Dependency Intelligence]
    end

    subgraph PROVIDER[Flagsmith]
        FS[Flagsmith Management API]
        FSDB[(Flagsmith PostgreSQL)]
    end

    subgraph OBSERVABILITY[Observability]
        DEMO[Demo Application]
        OTEL[OpenTelemetry Collector]
    end

    DEV --> UI
    DEV --> CLI
    UI <-->|REST / JWT| API
    API --> DB
    API --> REDIS
    REDIS --> WORKER
    WORKER --> API
    API <-->|Management API| FS
    FS --> FSDB
    API --> RISK
    API --> GRAPH
    DEMO --> OTEL
    OTEL -->|Authenticated OTLP| API
    CLI --> API
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS |
| Backend | Python 3.11+, FastAPI, Pydantic v2 |
| Database | PostgreSQL 16, SQLAlchemy 2.0, Alembic |
| Background processing | Redis 7, Redis Streams |
| Feature-flag provider | Official self-hosted Flagsmith |
| Observability | OpenTelemetry SDK and Collector |
| Testing | Pytest, unittest, Playwright |
| Infrastructure | Docker, Docker Compose |
| CLI | Python companion package |

FlagForge and Flagsmith use separate databases and communicate through the supported Flagsmith Management API.

---

# 🧪 Testing, Verification & Engineering Results

FlagForge has undergone backend, frontend, CLI, infrastructure, database, browser and repository-scanning verification.

The following results are recorded in the final verification report dated **29 November 2026**.

## Automated Test Results

| Test area | Verified outcome |
|---|---|
| Backend | **72 tests passed** |
| CLI | **15 tests passed** |
| Setup scripts | **3 passed, 1 skipped** |
| Frontend lint | Passed |
| TypeScript validation | Passed |
| Production build | Passed — 20 route entries generated |
| Dependency audit | 0 vulnerabilities reported in the recorded run |
| Browser E2E | 1 Playwright test passed |
| Docker Compose | Configuration validation passed |
| Docker Full profile | 10 long-running services healthy |
| Database migrations | Alembic at `010_nullable_rollout_velocity` head |
| Worker recovery | Queued job recovered successfully after restart |
| OTLP and risk flow | Successfully exercised with synthetic telemetry |
| Markdown links | 52 relative links checked across 68 Markdown files; 0 broken |

### Backend Coverage

The 72 backend tests cover areas including:

- Authentication and JWT behaviour.
- Organization membership and tenant isolation.
- Role-based authorization.
- Database CRUD operations.
- Credential encryption.
- SSRF protections.
- Provider-client behaviour.
- Signed webhook validation and deduplication.
- Repository scanning.
- Dependency graph logic.
- Chaos Lab safety boundaries.
- Telemetry ingestion.
- Risk calculations.
- Release and cleanup services.

### Frontend & Browser Testing

The frontend verification included:

- ESLint.
- TypeScript compilation.
- Production build.
- Dependency audit.
- Headed Chromium browser testing.

The browser workflow covered **17 user-facing route views**, including:

- Authentication and account workflows.
- Organization, project and environment creation.
- Reload persistence.
- Feature-flag workflows.
- Code Scanner.
- Dependency visualization.
- Release Guardian.
- Chaos Lab.
- Telemetry empty-state handling.
- Incidents.
- Cleanup Studio.
- Integration validation.
- Responsive layout at 390px width.

### Infrastructure & Runtime Testing

The recorded local Full profile verification included:

- 10 healthy long-running services.
- Successful database migration jobs.
- PostgreSQL and Redis connectivity.
- Worker restart and job recovery.
- OpenTelemetry ingestion.
- Risk Engine evaluation.

An isolated synthetic telemetry run recorded:

| Measurement | Observed result |
|---|---:|
| Total requests | 76 |
| Successful requests | 75 |
| Intentional demo errors | 1 |
| Risk confidence | Sufficient |
| Risk classification | High |
| Risk score | 50.35 |

These are synthetic QA observations, not customer or production traffic.

## 🌍 Multi-Repository Scanner Experiment

To examine how FlagForge's scanner behaves across different codebases, five independent public Flagsmith repositories were scanned using pinned upstream commit SHAs.

Source archives were inspected without executing repository code.

| Repository | Language | Supported files | References found | Scan time |
|---|---|---:|---:|---:|
| flagsmith-js-client | TypeScript | 49 | 14 | 1.57 s |
| flagsmith-python-client | Python | 33 | 20 | 1.39 s |
| flagsmith-nodejs-client | TypeScript | 70 | 14 | 1.75 s |
| flagsmith-go-client | Go | 0 | 0 | 1.24 s |
| flagsmith-java-client | Java | 0 | 0 | 1.25 s |
| Local polyglot sample | Python + TypeScript | 2 | 3 | — |

### What this experiment demonstrates

- Source discovery across multiple independent repositories.
- Python and TypeScript scanning behaviour.
- Literal feature-flag reference extraction.
- Dynamic-reference identification.
- Pinned commit-based reproducibility.
- Safe archive inspection without executing scanned code.

The local sample identified `checkout_v2_redesign`, `instant_refunds` and one dynamic reference.

**Benchmark interpretation:** These runs demonstrate scanning behaviour and capability observations, not precision, recall or universal language support. Go and Java were not supported by the tested scanner implementation.

Detailed commit SHAs, archive sizes, scan results and reproduction commands are available in the [Multi-Repository Scanning Report](docs/MULTI_REPO_SCANNING_REPORT.md).

---

# ⚡ Getting Started

## Prerequisites

- Docker Desktop or Docker Engine with Docker Compose v2.
- Python 3.11 or newer.
- Node.js 20 or newer for frontend development and tests.
- Git.

## Clone the Repository

```bash
git clone https://github.com/shivamBhela/FlagForge.git
cd FlagForge
```

## Configure the Environment

```bash
python scripts/ensure_env.py
```

This prepares the local environment configuration. The generated `.env` is gitignored and should never be committed.

## Start FlagForge

Windows PowerShell:

```powershell
.\setup.ps1 -Profile Full
```

Linux or macOS:

```bash
./setup.sh Full
```

The setup process validates the configuration, starts the selected Docker services and performs service health checks.

Available profiles:

| Profile | Components |
|---|---|
| Core | API, worker, databases, Redis and Flagsmith |
| Dashboard | Core + web dashboard |
| Observability | Core + Collector and demo app |
| Full | Complete local demonstration stack |

For service operations, troubleshooting and data-preserving shutdown instructions, see [Docker Setup](docs/DOCKER_SETUP.md).

---

# 💻 Companion CLI

FlagForge includes a Python companion CLI for source inspection and read-only release workflows.

Install it from the repository root:

```bash
python -m pip install -e ./cli
```

Explore the commands:

```bash
flagforge --help
flagforge doctor
flagforge scan examples/flagforge-feature-flag-sample
flagforge scan-repo https://github.com/Flagsmith/flagsmith-js-client
flagforge dependencies
```

Pin a repository scan to a specific commit:

```bash
flagforge scan-repo https://github.com/Flagsmith/flagsmith-js-client --ref <commit-sha>
```

The CLI delegates supported provider commands to the official Flagsmith CLI. Environment comparison is read-only, and CLI synchronization is dry-run only.

See [CLI Documentation](cli/README.md) for full command details.

---

# 🔐 Security & Release Safety

Security and evidence quality are core design principles of FlagForge.

The project includes:

- Organization-scoped access controls.
- Role-based authorization.
- Encrypted integration credentials.
- Protected repository-scanning workflows.
- Safe archive extraction and input restrictions.
- Authenticated telemetry ingestion.
- Risk-based release guidance.
- Human review before cleanup actions.

FlagForge is designed to provide informed recommendations rather than silently make risky production changes.

The documented local Docker deployment is intended for development and demonstration. Public ingress, TLS, high availability and independent penetration testing have not been verified.

For more information, see [Security Documentation](docs/SECURITY.md).

---

# 📚 Documentation

Explore the project documentation:

| Documentation | Description |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System design and data flow |
| [Docker Setup](docs/DOCKER_SETUP.md) | Installation and service management |
| [Self-Hosted Quickstart](docs/SELF_HOSTED_QUICKSTART.md) | Local setup guide |
| [Flagsmith Setup](docs/FLAGSMITH_SETUP.md) | Provider connection configuration |
| [Integrations](docs/INTEGRATIONS.md) | External integration workflows |
| [Backend](backend/README.md) | API and backend architecture |
| [Frontend](frontend/README.md) | Dashboard and user workflows |
| [CLI](cli/README.md) | Terminal commands and scanning |
| [Demo Application](demo-app/README.md) | Synthetic application and telemetry |
| [Tests](tests/README.md) | Test structure and execution |
| [Examples](examples/flagforge-feature-flag-sample/README.md) | Reproducible scanner example |
| [Verification](docs/VERIFICATION_REPORT.md) | Test evidence and QA results |
| [Scanner Evaluation](docs/MULTI_REPO_SCANNING_REPORT.md) | Independent repository experiments |
| [Known Limitations](docs/KNOWN_LIMITATIONS.md) | Current implementation boundaries |

---

# 🎯 Project Vision

FlagForge aims to make feature-flag management more intelligent, transparent and safer.

Instead of treating feature flags as isolated configuration values, FlagForge connects them to the source code, dependencies, runtime evidence and release decisions that surround them.

It helps development teams move from simply managing flags to understanding their wider engineering impact.

**Better visibility. Better decisions. Safer releases.**

<div align="center">

## ⚒️ FLAGFORGE

### Understand Your Flags. Visualize Your Impact. Release with Confidence.

Built around [Flagsmith](https://github.com/Flagsmith/flagsmith).

[![GitHub](https://img.shields.io/badge/GitHub-FlagForge-181717?style=for-the-badge&logo=github)](https://github.com/shivamBhela/FlagForge)
[![Apache 2.0](https://img.shields.io/badge/Open%20Source-Apache%202.0-blue?style=for-the-badge)](LICENSE)

</div>
