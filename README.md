<div align="center">

# ⚒️ FlagForge

### Intelligent Feature-Flag Release Intelligence & Safety Platform

**Find where flags are used. Understand blast radius. Make defensible, data-backed release decisions.**

[![Flagsmith](https://img.shields.io/badge/Built%20around-Flagsmith-16a34a?style=flat-square)](https://github.com/Flagsmith/flagsmith)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)

[Architecture](docs/ARCHITECTURE.md) · [Docker Setup](docs/DOCKER_SETUP.md) · [Verification Report](docs/VERIFICATION_REPORT.md) · [Multi-Repo Benchmark](docs/MULTI_REPO_SCANNING_REPORT.md) · [Known Limitations](docs/KNOWN_LIMITATIONS.md)

</div>

---

## 1. What is FlagForge?

Feature flags are essential for progressive delivery, trunk-based development, and canary deployments. However, as engineering teams scale, flags create invisible complexity:
- **Where are flags actually evaluated in source code?**
- **What downstream services, database queries, and UI components break if a flag is flipped?**
- **Is a rollout degrading latency or triggering error spikes right now?**
- **How do we identify dead, forgotten flags and clean them up safely?**

**FlagForge is a dedicated release intelligence and safety layer built around [Flagsmith](https://github.com/Flagsmith/flagsmith).** It connects to Flagsmith instances, scans repositories for AST flag invocations, computes blast-radius dependency topologies, ingests real-time OpenTelemetry metrics, and calculates deterministic release-risk scores.

> **Provider Separation:** Flagsmith remains the authoritative provider and source of truth for flag configuration and SDK evaluation. FlagForge never replaces Flagsmith; it provides intelligence, static analysis, and observability around it.

---

## 2. Core Capabilities

| Capability | What It Does | Why It Matters |
|---|---|---|
| 🔍 **AST Code Scanner** | Parses Python AST and TypeScript/JavaScript sources to extract exact file, line number, and call arguments. | Eliminates guesswork regarding where flags exist in production codebases. |
| 🕸️ **Dependency Topology** | Constructs directed graphs linking flags to components, API services, and databases with blast-radius estimation. | Visualizes cascade risks before flipping a toggle in Production. |
| 🛡️ **Release Guardian** | Deterministically scores release risk (0–100) and issues policy recommendations (`ALLOW`, `WARN`, `BLOCK`). | Prevents dangerous rollouts during telemetry regressions or high dependency risk. |
| 📈 **Runtime Telemetry** | Ingests OTLP latency histograms and error distributions with tenant attribution. | Connects flag states directly to production health metrics. |
| 🧪 **Chaos Lab** | Synthetic simulation sandbox modeling provider outages and fallback behaviors in Staging. | Allows operators to test resilience without impacting customer traffic. |
| 🧹 **Cleanup Studio** | AST-based dead code analysis highlighting obsolete toggles and generating human-reviewable diffs. | Reduces technical debt and prevents flag accumulation. |
| 💻 **Companion CLI** | Standalone command-line tool for local static analysis, archive scanning, and environment diffing. | Enables shift-left CI checks before pushing code. |

---

## 3. Architecture Overview

```mermaid
flowchart TD
    subgraph Clients["Developers & Clients"]
        WebUI["Next.js 16 Web Dashboard<br/>(Tailwind, Canvas Graph)"]
        CLI["FlagForge Companion CLI<br/>(Local & Archive Scanner)"]
    end

    subgraph FlagForge["FlagForge Core Platform"]
        API["FastAPI Backend<br/>(Async, Multi-Tenant, RBAC)"]
        Scanner["AST Scanner & Dependency Engine"]
        Guardian["Release Guardian Risk Engine"]
        Worker["Redis Task Worker<br/>(Async Scans & Webhooks)"]
    end

    subgraph Storage["Persistence & Caching"]
        PG[(PostgreSQL 16<br/>Alembic Migrations)]
        Redis[(Redis 7<br/>Queues & Rate Limiting)]
    end

    subgraph Telemetry["Observability"]
        OTel["OpenTelemetry Collector"]
        DemoApp["Instrumented Demo Service"]
    end

    subgraph Provider["Feature Flag Provider"]
        Flagsmith["Flagsmith Management API<br/>(Cloud or Self-Hosted)"]
    end

    WebUI -->|REST / JWT| API
    CLI -->|Local File Access| Scanner
    API -->|Async SQLAlchemy| PG
    API -->|Job Dispatch| Redis
    Redis --> Worker
    Worker --> Scanner
    Worker --> Guardian
    DemoApp -->|OTLP Metrics| OTel
    OTel -->|Authenticated Push| API
    Flagsmith -.->|Webhooks (HMAC-SHA256)| API
    API -.->|Encrypted Management Read| Flagsmith
```

---

## 4. Technology Stack

- **Backend:** FastAPI, Python 3.11+, SQLAlchemy 2.0 (asyncio), Pydantic v2, Alembic, Fernet cryptography.
- **Frontend:** Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS, Lucide React, Playwright.
- **Data & Caching:** PostgreSQL 16, Redis 7 (persistent appendonly).
- **Telemetry:** OpenTelemetry Collector, OTLP metric pipelines.
- **Infrastructure:** Docker Compose v2 (Core, Dashboard, Observability, and Full profiles).

---

## 5. Repository Structure

```
FlagForge/
├── backend/                  # FastAPI async backend service
│   ├── alembic/              # Database migration versions (001–010)
│   ├── app/                  # Application core, models, schemas, and API routes
│   └── tests/                # Comprehensive pytest suite (67 passed tests)
├── frontend/                 # Next.js 16 App Router web application
│   ├── src/                  # App routes, components, and contexts
│   └── e2e/                  # Playwright browser end-to-end test suite
├── cli/                      # Companion command-line tool
│   ├── flagforge_cli.py      # Standalone CLI implementation
│   └── tests/                # CLI unittest test suite (12 passed tests)
├── demo-app/                 # OpenTelemetry instrumented demonstration microservice
├── docs/                     # Architectural specs, QA reports, and setup guides
│   ├── ARCHITECTURE.md       # Deep architectural specification
│   ├── DOCKER_SETUP.md       # Container deployment and profile guide
│   ├── VERIFICATION_REPORT.md # Master QA verification report (100% pass)
│   ├── MULTI_REPO_SCANNING_REPORT.md # 6-repository benchmark evaluation
│   ├── KNOWN_LIMITATIONS.md  # Explicit boundaries and limitations
│   └── SECURITY_REVIEW.md    # Security, tenant isolation, and SSRF models
├── examples/                 # Sample feature-flag projects for local testing
├── scripts/                  # Health check, environment validation, and recovery scripts
└── docker-compose.yml        # Multi-service production-ready orchestration
```

---

## 6. Getting Started (Local Quickstart)

### Prerequisites
- Docker Engine & Docker Compose v2, OR
- Python 3.11+ and Node.js 20+

### Option A: Running with Docker Compose (Recommended)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/shivamBhela/FlagForge.git
   cd FlagForge
   ```

2. **Initialize Environment Configuration:**
   ```bash
   # Automatically creates a secure .env with isolated encryption keys
   python scripts/ensure_env.py
   ```

3. **Start the Core Stack:**
   ```bash
   docker compose --profile core up -d
   ```
   Or launch the full platform including OpenTelemetry and the demo microservice:
   ```bash
   docker compose --profile full up -d
   ```

4. **Verify Service Health:**
   ```powershell
   .\scripts\health-check.ps1
   ```
   - **Frontend Dashboard:** [http://localhost:3000](http://localhost:3000)
   - **Backend API Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
   - **Health Endpoint:** [http://localhost:8000/healthz](http://localhost:8000/healthz)

---

### Option B: Local Native Setup (Without Docker)

#### 1. Backend Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
# Accessible at http://localhost:3000
```

#### 3. CLI Installation
```bash
pip install -e ./cli
flagforge --help
```

---

## 7. Using the Companion CLI

The FlagForge CLI provides local developers with instant static analysis and repository inspection:

```bash
# Verify CLI installation and environment health
flagforge doctor

# Scan current directory for feature flag references
flagforge scan .

# Scan an external public GitHub repository
flagforge scan-repo https://github.com/Flagsmith/flagsmith-js-client

# Map flag dependencies across components
flagforge dependencies

# Generate a formatted markdown release report
flagforge report --format markdown
```

---

## 8. Verified QA & Testing Results

Every subsystem in FlagForge is backed by reproducible automated tests. No historical test counts or unverified claims are reported.

```
======================================================================
FLAGFORGE TEST SUITE EXECUTION SUMMARY (2026-11-29)
======================================================================
1. Backend Tests (pytest)        : 67 passed in 28.86s
2. CLI Companion Tests (unittest): 12 passed in 0.068s
3. Setup Script Tests (pytest)   : 3 passed, 1 skipped (Windows symlink)
4. Frontend ESLint               : 0 warnings, 0 errors
5. Frontend TypeScript Check     : 0 type errors
6. Frontend Production Build     : 20 routes compiled successfully
7. Frontend E2E (Playwright)     : 1 workflow passed (18 route views verified)
8. Multi-Repo Scanner Evaluation : 6 repositories verified (5 remote + 1 local)
======================================================================
TOTAL PASS RATE: 100% of applicable tests passed
======================================================================
```
For complete logs and test case lists, see the [Master Verification Report](docs/VERIFICATION_REPORT.md).

---

## 9. Security & Safety Guarantees

- **Strict Multi-Tenant Isolation:** Enforced on every database query using authenticated organization contexts. Cross-tenant access is tested and rejected with HTTP 403/404.
- **SSRF Hardening:** URL validation blocks private IP ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), AWS/GCP cloud metadata (`169.254.169.254`), and loopback addresses.
- **Credential Encryption at Rest:** API tokens and webhook secrets are encrypted with Fernet authenticated encryption before database storage.
- **Brute-Force Rate Limiting:** Redis-backed rate limiting on authentication routes with fail-closed behavior during store interruptions.
- **No In-Place Code Mutation:** Scanning and CLI diffing are strictly read-only and never alter provider state without operator review.

---

## 10. Honest Boundaries & Current Limitations

In adherence to technical truth and open-source transparency:
1. **Rollback Endpoint is HTTP 501:** Automated rollback execution returns `501 Not Implemented`. Because multi-provider state reconciliation cannot be guaranteed atomic without distributed transactions, rollback actions require manual confirmation in the Flagsmith console.
2. **Chaos Lab is Synthetic:** The Chaos simulation exercises Staging topologies and telemetry graphs synthetically; it does not inject actual network partition faults into third-party cloud infrastructure.
3. **Scanner Language Coverage:** Static AST scanning is currently implemented for Python and TypeScript/JavaScript. Go, Java, Rust, and C# are safely identified as unsupported.
4. **Missing Telemetry Policy:** When telemetry is missing or unavailable, Release Guardian defaults to conservative risk scoring and mandates manual approval.

See [Known Limitations](docs/KNOWN_LIMITATIONS.md) for full architectural boundary conditions.

---

## 11. Documentation Directory

- [System Architecture](docs/ARCHITECTURE.md)
- [Docker Setup & Profiles](docs/DOCKER_SETUP.md)
- [Master Verification Report](docs/VERIFICATION_REPORT.md)
- [Multi-Repository Scanning Benchmark](docs/MULTI_REPO_SCANNING_REPORT.md)
- [Known Limitations](docs/KNOWN_LIMITATIONS.md)
- [Security Review](docs/SECURITY_REVIEW.md)
- [Flagsmith Setup Guide](docs/FLAGSMITH_SETUP.md)
- [CLI Reference Manual](cli/README.md)
- [Backend Documentation](backend/README.md)
- [Frontend Documentation](frontend/README.md)
- [Demo Application](demo-app/README.md)

---

<div align="center">
Built with precision for reliable, transparent feature-flag engineering.
</div>
