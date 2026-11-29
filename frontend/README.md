# FlagForge Frontend Application

The FlagForge Frontend is a high-performance Next.js web application providing a responsive, dark-themed command center for release engineers, developers, and platform teams.

---

## Architecture & Tech Stack

- **Framework:** Next.js 16 (App Router)
- **Language:** TypeScript 5+ (Strict mode)
- **Styling:** Tailwind CSS with Lucide React icons
- **State Management & Data Fetching:** React Hooks, Context API, and resilient API client utilities
- **Interactive Visualizations:** Canvas / SVG dependency graph rendering and real-time telemetry metrics
- **E2E Testing:** Playwright test suite for headless and headed browser verification

---

## Directory Structure

```
frontend/
├── src/
│   ├── app/              # App router pages and layouts
│   │   ├── (auth)/       # Authentication views (login, register)
│   │   ├── dashboard/    # Main operations dashboard & topology graph
│   │   ├── flags/        # Flag registry, health, and status
│   │   ├── scanner/      # Repository code scanner & reference findings
│   │   ├── guardian/     # Release Guardian risk evaluation & policy checks
│   │   ├── chaos/        # Chaos Lab synthetic simulation center
│   │   ├── cleanup/      # Cleanup Studio AST dead-code preview
│   │   ├── monitor/      # Live telemetry and incident monitoring
│   │   └── settings/     # Org, Project, Integrations, and Team settings
│   ├── components/       # Reusable UI components (Sidebar, TopNav, Cards, Modals)
│   ├── context/          # React contexts (AuthContext, OrgContext, ToastContext)
│   ├── lib/              # API clients, auth helpers, formatting utilities
│   └── types/            # TypeScript interfaces and shared API response models
├── e2e/                  # Playwright end-to-end browser test suites
├── public/               # Static assets, branding, and icons
├── Dockerfile            # Multi-stage production build container
├── package.json          # Node dependencies and project scripts
└── tsconfig.json         # TypeScript compiler options
```

---

## Major Features & Views

1. **Dashboard & Topology:** Interactive visualization of active flags, blast-radius graphs, and deployment environment statuses across Staging and Production.
2. **Scanner Command Center:** Trigger and inspect static scans across local or remote repositories; drill into exact line numbers and syntax nodes where flags are called.
3. **Release Guardian:** Real-time risk scoring, policy evaluation, and release recommendation banners (`ALLOW`, `WARN`, `BLOCK`).
4. **Chaos Lab:** Synthetic failure simulation sandbox allowing operators to simulate provider latency spikes, network partitions, and fallback degradation without impacting production traffic.
5. **Cleanup Studio:** Automated AST dead-code analysis highlighting obsolete flags, uncalled conditional blocks, and proposed cleanup diffs.
6. **Multi-Tenant Org & Project Selector:** Instant workspace switching with tenant context propagation across all views.

---

## Getting Started

### Prerequisites
- Node.js 18+ (Node 20+ recommended)
- npm or yarn

### Installation & Development
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```
The application will be accessible at `http://localhost:3000`.

### Building for Production
```bash
# Type check and build
npm run build

# Start production server
npm start
```
All 20 application routes compile cleanly to static/dynamic server pages with zero TypeScript or build errors.

### Code Quality & Testing
```bash
# Run ESLint
npm run lint

# Run Playwright E2E tests (requires running backend/Compose services)
npm run test:e2e
```
