# FlagForge dashboard

The dashboard turns feature-flag and release evidence into workflows developers can inspect: project context, source references, dependency relationships, telemetry, risk guidance and reviewable cleanup candidates. It is a Next.js App Router application using React, TypeScript and Tailwind CSS.

## Main workflows

- **Projects and environments:** create and switch organization-scoped workspaces.
- **Feature flags:** inspect synchronized provider records and environment state when a Flagsmith connection is configured.
- **Code Scanner:** register an authorized GitHub repository and review source references with file and line evidence.
- **Dependency Map:** explore source-backed links and refresh the graph.
- **Release Guardian and Policies:** evaluate deterministic risk and adjust organization policy within role permissions.
- **Live Monitor and Incidents:** inspect ingested metric windows and incident history; an empty telemetry window is shown as missing evidence.
- **Chaos Lab:** run synthetic Staging scenarios. It does not send load or mutate Flagsmith.
- **Cleanup Studio:** review candidates and a diff preview. Changes require human approval; the app-owned external GitHub PR lifecycle has not been live-verified.
- **Integrations and Settings:** configure Flagsmith/GitHub connections and manage organization membership.

The interface presents risk advice rather than executing provider rollback. The backend rollback endpoint remains disabled with HTTP 501.

## API and session behavior

The API base URL is provided at build time through NEXT_PUBLIC_API_URL; local Docker defaults to http://localhost:8000. The browser API client attaches the signed-in FlagForge session to protected requests. Provider Management API keys remain on the backend and are never frontend build variables.

For an integrated local environment, use the root setup instructions and browse to http://localhost:3000. To work on the frontend by itself:

    cd frontend
    npm ci
    npm run dev

## Quality checks

    npm run lint
    npx tsc --noEmit
    npm run build
    npm run test:e2e

The E2E suite uses Playwright to exercise registration, persistence, organization/project/environment flows, route navigation, validation, synthetic workflows and responsive layout. It requires the test API/database environment described in docs/VERIFICATION_REPORT.md. For a clean browser install, run npx playwright install chromium.

The frontend is part of the complete local demonstration; it is not a public hosted service.