# FlagForge Test Suites & QA Verification

This directory documents the comprehensive testing suites across the FlagForge architecture, covering backend unit and integration tests, CLI command parsing, frontend end-to-end tests, security validations, and multi-repository scanning benchmarks.

---

## Test Categories & Locations

| Component | Location | Framework | Focus Area |
| --- | --- | --- | --- |
| **Backend** | `backend/tests/` | `pytest` + `pytest-asyncio` | DB schemas, multi-tenant isolation, JWT auth, RBAC, AST scanner, crypto/SSRF, background workers |
| **CLI** | `cli/tests/` | `unittest` | Command line flags, doctor diagnostics, local AST scanning, dependency extraction, exit codes |
| **Setup & Scripts** | `scripts/tests/` | `pytest` | Environment validator (`ensure_env.py`), file permissions, path resolution |
| **Frontend E2E** | `frontend/e2e/` | `Playwright` (TypeScript) | Full user journeys across all 18 routes, auth persistence, organization/project CRUD, Chaos simulation |
| **Multi-Repo Scanning** | `docs/MULTI_REPO_SCANNING_REPORT.md` | FlagForge Scanner | Static AST flag detection benchmarks evaluated against external public repositories |

---

## Executing the Test Suites

### 1. Backend Tests (67 tests)
```bash
cd backend
python -m pytest tests/ -v
```
- **Execution time:** ~50–55 seconds
- **Dependencies:** None (uses in-memory `aiosqlite` fixtures)
- **Coverage:** 100% pass across all 67 test cases including:
  - `test_db_schema.py`: Foreign keys, cascade rules, indexing, UUID generation
  - `test_tenancy.py`: Strict cross-tenant isolation and data leakage prevention
  - `test_auth.py`: Token refresh, password hashing, RBAC permissions
  - `test_crypto_ssrf.py`: URL sanitization, private IP rejection, AWS/GCP metadata blocking
  - `test_remediation_security_and_scanner.py`: Real source tree parsing, default fallbacks, AST extraction
  - `test_background_jobs.py` & `test_worker_recovery.ps1`: Redis job persistence across service restarts

### 2. CLI Tests (12 tests)
```bash
# From repository root
python -m unittest discover -s cli/tests -v
```
- **Execution time:** ~1–2 seconds
- **Coverage:** 12 passed tests verifying `doctor`, `scan`, `dependencies`, `report`, and parameter validation.

### 3. Setup Script Tests (4 tests)
```bash
python -m pytest scripts/tests/ -v
```
- Validates `.env` checking, variable existence, and platform path handling.

### 4. Frontend Typecheck, Lint & Production Build
```bash
cd frontend
npx tsc --noEmit
npm run lint
npm run build
```
- **TypeScript:** Clean compilation with 0 errors.
- **ESLint:** Clean with 0 warnings or errors.
- **Production Build:** Successfully generates 20 application routes.

### 5. Frontend End-to-End Tests (Playwright)
```bash
cd frontend
# Ensure Docker Compose stack or local backend is running at http://localhost:8000
npm run test:e2e
```
- Simulates registration, login, navigation across all modules, synthetic chaos injection, and responsive mobile layout verification.

---

## Test Evidence & Detailed Reports

For complete historical logs, execution metrics, and limitations:
- [Verification Report](../docs/VERIFICATION_REPORT.md)
- [Multi-Repository Scanning Report](../docs/MULTI_REPO_SCANNING_REPORT.md)
- [Known Limitations](../docs/KNOWN_LIMITATIONS.md)
