# FlagForge Backend Service

The FlagForge Backend is an asynchronous FastAPI service providing tenant-isolated feature flag release intelligence, static code scanning, blast-radius dependency graph analysis, real-time risk assessment, OpenTelemetry ingestion, and Flagsmith synchronization.

---

## Architecture Overview

- **Framework:** FastAPI (Python 3.11+) with async/await native endpoints.
- **ORM & Database:** SQLAlchemy 2.0 (asyncio engine) backed by PostgreSQL 16 (with connection pooling and strict tenant schemas).
- **Migrations:** Alembic versioned schema migrations (`001_initial_schema` through `010_nullable_rollout_velocity`).
- **Authentication & RBAC:** Argon2id password hashing, PyJWT-based bearer tokens, and role-based access control (`OWNER`, `ADMIN`, `DEVELOPER`, `VIEWER`).
- **Background Processing:** Redis-backed worker queues for asynchronous repository scanning and webhook reconciliation.
- **Telemetry Ingestion:** Authenticated OTLP (OpenTelemetry Protocol) metrics endpoints for real-time latency and error tracking.

---

## Directory Structure

```
backend/
├── alembic/              # Database migration environments and version scripts
│   ├── versions/         # Incremental Alembic migration scripts
│   └── env.py            # Async migration runner configuration
├── app/
│   ├── api/              # Route controllers (auth, flags, scanner, guardian, chaos, etc.)
│   ├── core/             # Security, configuration, database session, SSRF protections
│   ├── models/           # SQLAlchemy ORM database models
│   ├── schemas/          # Pydantic request/response validation schemas
│   ├── services/         # Business logic (code scanner, AST parser, risk engine, sync)
│   └── main.py           # Application factory, middleware, and CORS configuration
├── tests/                # Comprehensive pytest suite (unit, integration, security, AST)
├── Dockerfile            # Container definition for API and Worker services
└── requirements.txt      # Pinned Python package dependencies
```

---

## Key Capabilities

1. **Multi-Tenant Isolation:**
   All workspace, project, flag, scan, and telemetry queries are strictly filtered by the authenticated user's active Organization ID. Cross-tenant access is tested and prevented at the database query level.

2. **Real Source Code Scanner:**
   - Scans local directories or remote GitHub repositories.
   - AST-based parsing for Python (`ast`) and JavaScript/TypeScript regex extractors for feature flag usage patterns (e.g., `has_feature`, `is_feature_enabled`).
   - Resolves literal references, default fallbacks, and detects dynamic/unresolved flag invocations.

3. **Dependency Mapping & Risk Assessment:**
   - Evaluates blast radius by tracing flag evaluations across files, components, and environments.
   - Calculates a deterministic Release Risk Score (0–100) and assigns an actionable risk band (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) based on rollout velocity, telemetry anomalies, and dependency density.

4. **Flagsmith Integration & Synchronization:**
   - Supports connecting Flagsmith Cloud or self-hosted instances via encrypted API credentials.
   - Ingests projects, environments, and feature flag states.
   - Webhook endpoint with HMAC signature validation and replay deduplication.

---

## Local Development & Setup

### Prerequisites
- Python 3.11+
- PostgreSQL 16+
- Redis 7+

### Environment Configuration
Copy `.env.example` from the repository root or set:
```bash
DATABASE_URL=postgresql+asyncpg://flagforge:flagforge@localhost:5432/flagforge
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secure-secret-key-at-least-32-chars
FLAGFORGE_ENCRYPTION_KEY=your-32-byte-base64-encryption-key
```

### Running Locally
```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Running Backend Tests

The test suite covers database schemas, authentication, tenant isolation, crypto/SSRF safety, background workers, and AST parsing:

```bash
# From backend directory
python -m pytest tests/ -v
```
All 67 tests run deterministically against in-memory SQLite (`aiosqlite`) fixtures with no external service dependencies required.
