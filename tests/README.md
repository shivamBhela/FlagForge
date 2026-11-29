# Testing FlagForge

FlagForge uses focused test suites for backend behavior, CLI parsing, setup helpers and browser workflows. This page explains how to reproduce them; the dated outcomes and environment details are in docs/VERIFICATION_REPORT.md.

## Test layout

| Area | Files | What it checks |
| --- | --- | --- |
| Backend | backend/tests | Auth, organization roles, tenant isolation, schema behavior, integrations, scanner, risk, telemetry, worker jobs and API contracts. |
| Companion CLI | cli/tests | Command validation, source scanning, archive safeguards, provider output handling and key redaction. |
| Setup helpers | scripts/tests | Environment generation, path handling and safe file operations. |
| Browser E2E | frontend/e2e | User registration, session restoration, tenant/project/environment workflows, page navigation, validation and mobile layout. |
| Repository benchmark | docs/MULTI_REPO_SCANNING_REPORT.md | Manual read-only scan runs against distinct public repositories and a local ground-truth sample. |

## Run checks

Install the Python requirements first:

    python -m pip install -r backend/requirements.txt
    python -m pip install -e ./cli

Then run from the repository root:

    python -m pytest -q backend/tests
    python -m unittest discover -s cli/tests -v
    python -m pytest -q scripts/tests

Frontend checks require Node.js and npm:

    cd frontend
    npm ci
    npm run lint
    npx tsc --noEmit
    npm run build

The browser workflow also requires the FlagForge services and database. Start the local Full Compose profile, install Chromium if needed with npx playwright install chromium, then run npm run test:e2e from frontend.

## Test data and external services

Backend API tests use isolated fixtures and mock provider responses where external credentials are unavailable. CLI comparison tests use mock provider responses; they do not change live Flagsmith environments. The browser E2E suite creates a disposable local QA account and synthetic tenant data. Public archive benchmarks download source archives read-only and never execute repository code. Record a failed run as failed; a skipped test is not a pass.